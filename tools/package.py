"""Build or verify the reviewed MailPilot release, using only the standard library."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from install import SKILL_FILES, VERSION, check_path, file_mode, validate

NAME = f"MailPilot-{VERSION}"
ARCHIVE = NAME + ".zip"
CHECKSUM = ARCHIVE + ".sha256"

# Review new files individually. Local notes and test runs must stay private.
PUBLIC_FILES = frozenset({
    ".gitattributes", ".gitignore", ".github/workflows/tests.yml",
    "CHANGELOG.md", "CONTRIBUTING.md", "LICENSE", "README.md", "README.zh-CN.md",
    "README.en.md",
    "SECURITY.md", "install.py", "tools/package.py",
    "docs/architecture.md", "docs/guest.md", "docs/installation.md", "docs/usage.md",
    f"docs/release-{VERSION}.md",
    "examples/conversations.json", "examples/build_previews.py", "examples/preview.html",
    "examples/starfield/episode.txt", "examples/starfield/schedule.csv",
    "tests/test_catalog.py", "tests/test_delivery.py", "tests/test_inbound.py",
    "tests/test_install.py", "tests/test_models.py", "tests/test_operations.py",
    "tests/test_personal.py", "tests/test_pilot.py", "tests/test_render_v13.py",
    "tests/test_package.py", "tests/test_isolation.py",
}) | {f"skills/mailpilot/{path}" for path in SKILL_FILES}

EMAIL = re.compile(r"[\w.+-]+@([\w.-]+\.[a-z]{2,})", re.I | re.ASCII)
PRIVATE = {
    "local home": r"(?i)(?:[a-z]:[\\/]+users[\\/]+|/(?:Users|home)/)[\w.-]+",
    "thread ID": r"(?i)\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b",
    "mail or task ID": r"(?i)\b(?:[0-9a-f]{16}|(?:MP|G|O)-[0-9a-f]{12})\b",
    "private key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "token": r"(?i)\b(?:sk-|gh[pousr]_|github_pat_|ya29\.|AIza|Bearer\s+)[a-z0-9._-]{20,}",
    "credential": r"""(?ix)\b(?:api_key|client_secret|refresh_token|access_token|password)
                       ["']?\s*[:=]\s*["'][^"'\r\n]{8,}["']""",
}


def screen(name, data):
    """Reject likely private material without printing the matched text."""
    text = data.decode("utf-8")
    if "\0" in text or not text.strip():
        raise ValueError(f"Expected non-empty text in {name}")
    for domain in EMAIL.findall(text):
        if domain.lower() not in {"example.org", "example.net", "example.com"} and (
                not domain.lower().endswith((".test", ".invalid", ".example"))):
            raise ValueError(f"Non-example email address in {name}")
    for label, pattern in PRIVATE.items():
        if re.search(pattern, text):
            raise ValueError(f"Possible {label} in {name}")


def collect(root):
    files = {}
    for name in sorted(PUBLIC_FILES):
        path = root / name
        if (not check_path(path.parent) or not stat.S_ISREG(file_mode(path))
                or path.stat().st_nlink != 1):
            raise ValueError(f"Expected an unlinked regular file at {name}")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        screen(name, data)
        files[name] = data
    skill = {name: files[f"skills/mailpilot/{name}"] for name in SKILL_FILES}
    validate(skill)
    if files["LICENSE"] != skill["LICENSE"]:
        raise ValueError("Skill and project licenses differ")
    if f"## {VERSION}\n".encode() not in files["CHANGELOG.md"]:
        raise ValueError("Missing changelog entry")
    return files


def archive_bytes(files):
    """Use fixed metadata and stored text so bytes are independent of OS and zlib."""
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(f"{NAME}/{name}", (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, data)
    return stream.getvalue()


def checksum(data):
    return f"{hashlib.sha256(data).hexdigest()}  {ARCHIVE}\n".encode("ascii")


def check_pair(folder, expected):
    data = (folder / ARCHIVE).read_bytes()
    if (folder / CHECKSUM).read_bytes() != checksum(data):
        raise ValueError("ZIP checksum mismatch")
    if data != expected:
        raise ValueError("Release differs from the reviewed sources")


def check_links(checkout):
    for file in checkout.rglob("*.md"):
        for link in re.findall(r"\]\(([^)\s]+)\)", file.read_text(encoding="utf-8")):
            if link.startswith(("https://", "http://")):
                continue
            rel, _, fragment = link.partition("#")
            target = (file.parent / rel).resolve() if rel else file
            if not target.is_relative_to(checkout) or not target.is_file():
                raise ValueError(f"Broken link in {file.name}: {link}")
            if fragment and target.suffix == ".md":
                headings = re.findall(r"^#{1,6} (.+)$", target.read_text(encoding="utf-8"), re.M)
                anchors = {re.sub(r"[^\w -]", "", h.lower()).strip().replace(" ", "-")
                           for h in headings}
                if fragment not in anchors:
                    raise ValueError(f"Broken heading link in {file.name}: {link}")


def exercise(data):
    """Test the exact distribution using a disposable, offline Codex home."""
    with TemporaryDirectory() as tmp:
        temp = Path(tmp).resolve()
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if archive.testzip():
                raise ValueError("ZIP failed integrity check")
            archive.extractall(temp)
        checkout = temp / NAME
        check_links(checkout)
        home = temp / "isolated codex home"
        env = dict(os.environ, CODEX_HOME=str(home), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        env.pop("PYTHONPATH", None)

        def run(*args):
            subprocess.run([sys.executable, "-B", *args], cwd=checkout, env=env, check=True)

        preview = checkout / "examples/preview.html"
        original = preview.read_bytes()
        run("examples/build_previews.py")
        if preview.read_bytes() != original:
            raise ValueError("Rebuild examples/preview.html before packaging")
        run("-m", "unittest", "discover", "-s", "tests")
        for action in ("install", "doctor", "update", "uninstall"):
            run("install.py", action)
        if (home / "mailpilot").exists() or (home / "skills/mailpilot").exists():
            raise ValueError("Unexpected state or leftover installation")


def build(verify=False):
    files = collect(ROOT)
    data = archive_bytes(files)
    dist = ROOT / "dist"
    if verify:
        if not check_path(dist):
            raise ValueError("Missing release directory")
        check_pair(dist, data)
    exercise(data)
    if not verify:
        dist.mkdir(exist_ok=True)
        check_path(dist)
        with TemporaryDirectory(dir=dist) as stage:
            folder = Path(stage)
            (folder / ARCHIVE).write_bytes(data)
            (folder / CHECKSUM).write_bytes(checksum(data))
            check_pair(folder, data)
            for name in (ARCHIVE, CHECKSUM):
                (folder / name).replace(dist / name)
        check_pair(dist, data)
    print(f"Verified {len(files)} files in {dist / ARCHIVE}")
    print(checksum(data).decode("ascii").strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Check existing artifacts without writing them")
    try:
        build(parser.parse_args().verify)
    except (ValueError, OSError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"MailPilot: {exc}\n")
