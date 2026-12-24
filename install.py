"""Install the local MailPilot skill package using Python 3.10+."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile


SOURCE = Path(__file__).resolve().parent / "skills" / "mailpilot"
VERSION = "1.4.0"
RECEIPT = ".mailpilot-install.json"
BACKUP = ".mailpilot-rollback.zip"
PACKAGE = "mailpilot-codex/v1"
DIRECTORIES = {"agents", "scripts", "references", "templates", "assets"}
SKILL_FILES = frozenset({
    "SKILL.md", "LICENSE", "agents/openai.yaml",
    "references/commands.md", "references/delivery.md", "references/inbound.md",
    "references/loop.md", "references/setup.md",
    "scripts/account.py", "scripts/catalog.py", "scripts/delivery.py",
    "scripts/enrollment.py", "scripts/inbound.py", "scripts/ledger.py",
    "scripts/mailpilot.py", "scripts/models.py", "scripts/outbox.py",
    "scripts/policy.py", "scripts/receipts.py", "scripts/reporting.py", "scripts/storage.py",
    "scripts/work.py",
    "templates/compact.html", "templates/message.html",
})


def target_path(dest=None):
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    if not dest and not home.is_absolute():
        raise ValueError("Set CODEX_HOME to an absolute path or specify --dest")
    target = Path(dest).expanduser() if dest else home / "skills" / "mailpilot"
    target = target.absolute()
    if ".." in target.parts or target.name != "mailpilot":
        raise ValueError("--dest must point to a skill directory named mailpilot")
    if target == SOURCE or target in SOURCE.parents or SOURCE in target.parents:
        raise ValueError("Choose an installation path separate from the source package")
    state = (home / "mailpilot").absolute()
    if (target == state or target in state.parents or state in target.parents
            or any(p.casefold() in {".codex-mail", ".mailpilot"} for p in target.parts)):
        raise ValueError("Choose an installation path separate from private MailPilot data")
    return target


def file_mode(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Refusing a link or reparse point at {path}")
    return info.st_mode


def check_path(path):
    for item in [*reversed(path.parents), path]:
        try:
            if not stat.S_ISDIR(file_mode(item)):
                raise ValueError(f"Expected a directory at {item}")
        except FileNotFoundError:
            return False
    return True


def read_tree(root, *, expected=None):
    """Read regular package files. Runtime data lives outside the skill."""
    result = {}

    def visit(folder):
        for path in folder.iterdir():
            mode = file_mode(path)
            rel = path.relative_to(root)
            if stat.S_ISDIR(mode):
                if rel.parts[0] not in DIRECTORIES:
                    raise ValueError(f"Unexpected directory {path}")
                visit(path)
            elif not stat.S_ISREG(mode):
                raise ValueError(f"Expected a regular file at {path}")
            elif path.parent.name == "__pycache__" and path.suffix == ".pyc":
                continue
            elif expected is not None and rel.as_posix() not in expected:
                raise ValueError(f"Unexpected skill file {rel}. Use a clean release")
            else:
                result[rel.as_posix()] = path.read_bytes()

    visit(root)
    if expected is not None and (missing := expected.difference(result)):
        raise ValueError(f"Missing skill files: {', '.join(sorted(missing))}")
    return result


def validate(files):
    for required in ("SKILL.md", "LICENSE", "scripts/mailpilot.py"):
        if not files.get(required):
            raise ValueError(f"Missing {required}")
    if not re.search(rb"(?m)^name:\s*mailpilot\s*$", files["SKILL.md"]):
        raise ValueError("Expected the mailpilot skill")
    folded = set()
    for name, data in files.items():
        if name in ("SKILL.md", "LICENSE", BACKUP):
            continue
        parts = name.split("/")
        if (parts[0] not in DIRECTORIES or len(parts) < 2 or name.casefold() in folded
                or any(not p or p.startswith(".") or ":" in p or "\\" in p or p.endswith((".", " ")) for p in parts)):
            raise ValueError(f"Invalid package path {name!r}")
        folded.add(name.casefold())
        if name.endswith(".py"):
            compile(data, name, "exec")


def manifest(files, version):
    return {"package": PACKAGE, "version": version, "files": {
        name: hashlib.sha256(data).hexdigest() for name, data in files.items()
    }}


def read_managed(path):
    marker = path / RECEIPT
    if not os.path.lexists(marker) or not stat.S_ISREG(file_mode(marker)):
        raise ValueError(f"Unmanaged directory at {path}. Use the original installation method")
    files = read_tree(path)
    receipt = json.loads(files.pop(RECEIPT, b"{}"))
    version = receipt.get("version") if isinstance(receipt, dict) else None
    if not isinstance(version, str) or manifest(files, version) != receipt:
        raise ValueError(f"Local changes or invalid receipt in {path}. Save changes and restore the files first")
    validate(files)
    return files, version


def pack(files, version):
    payload = {name: data for name, data in files.items() if name != BACKUP}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in payload.items():
            archive.writestr(name, data)
        archive.writestr(RECEIPT, json.dumps(manifest(payload, version)))
    return stream.getvalue()


def unpack(files):
    if BACKUP not in files:
        raise ValueError("No earlier version to restore")
    with zipfile.ZipFile(io.BytesIO(files[BACKUP])) as archive:
        payload = {name: archive.read(name) for name in archive.namelist()}
    receipt = json.loads(payload.pop(RECEIPT, b"{}"))
    version = receipt.get("version") if isinstance(receipt, dict) else None
    if not isinstance(version, str) or manifest(payload, version) != receipt:
        raise ValueError("Damaged rollback snapshot")
    validate(payload)
    return payload, version


def deploy(target, old, new):
    """Verify a staged copy before swapping directories on the same volume."""
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".mailpilot-", dir=target.parent))
    previous, replacement = stage / "old", stage / "new"
    try:
        if new:
            files, version = new
            replacement.mkdir()
            for name, data in files.items():
                dest = replacement / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            (replacement / RECEIPT).write_text(
                json.dumps(manifest(files, version), indent=2, sort_keys=True), encoding="utf-8"
            )
            if read_managed(replacement) != new:
                raise ValueError("Staging verification failed")
        if old:
            target.rename(previous)
        try:
            if old and (not check_path(previous) or read_managed(previous) != old):
                raise ValueError("Files changed during installation")
            if new:
                if os.path.lexists(target):
                    raise ValueError(f"Destination already exists at {target}")
                replacement.rename(target)
        except BaseException:
            if old:
                if os.path.lexists(target):
                    raise ValueError(f"Destination busy. Original package retained at {previous}")
                previous.rename(target)
            raise
        if old:
            shutil.rmtree(previous)
    finally:
        # Preserve the old tree if rollback itself was interrupted.
        if not os.path.lexists(previous):
            shutil.rmtree(stage)


def check_runtime(target, version):
    """Exercise the installed CLI with disposable state and an empty dashboard."""
    script = target / "scripts" / "mailpilot.py"
    with tempfile.TemporaryDirectory(prefix="mailpilot-doctor-") as tmp:
        root = Path(tmp).resolve()
        state = root / "state"
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
        env.update(HOME=str(root), USERPROFILE=str(root), CODEX_HOME=str(root / "host"),
                   TMPDIR=str(root), TMP=str(root), TEMP=str(root))

        def probe(action):
            command = [sys.executable, "-B", "-E", "-S", "-X", "utf8", "-X",
                       f"pycache_prefix={root / 'cache'}", str(script), "--home", str(state), action]
            try:
                result = subprocess.run(command, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                        capture_output=True, check=True, timeout=20)
                return json.loads(result.stdout)
            except (subprocess.SubprocessError, ValueError) as exc:
                raise ValueError(f"Offline {action} check failed. Check Python, SQLite and the skill files") from exc

        schema = probe("schema")
        if not isinstance(schema, dict) or not isinstance(schema.get("actions"), dict):
            raise ValueError("Invalid installed CLI schema")
        if schema.get("version") != version:
            raise ValueError(f"Installed CLI version {schema.get('version')!r} differs from receipt {version}")
        if ("dashboard" not in schema["actions"] or probe("dashboard") != []
                or not (state / "state.sqlite3").is_file()):
            raise ValueError("Expected an empty dashboard in temporary SQLite storage")


def run(action, dest=None):
    if sys.version_info < (3, 10):
        raise ValueError("MailPilot requires Python 3.10 or newer")
    target = target_path(dest)
    exists = check_path(target)
    if not exists and action != "install":
        raise ValueError(f"No managed installation found at {target}")
    old = read_managed(target) if exists else None
    if action == "doctor":
        check_runtime(target, old[1])
        print(f"MailPilot {old[1]} verified at {target}")
        print(f"Python {sys.version.split()[0]} ({sys.executable})")
        print("Offline checks passed for CLI schema, version and a temporary SQLite dashboard.")
        print("Check Gmail and scheduled-task access in Codex during setup.")
        return
    if action == "uninstall":
        deploy(target, old, None)
        print(f"Removed {target}. Preferences and project data retained.")
        return
    if action == "rollback":
        files, version = unpack(old[0])
        print("Older versions may accept mail outside invitation threads. "
              "Keep monitoring off until grants have been reviewed.", file=sys.stderr)
    else:
        if not check_path(SOURCE):
            raise ValueError(f"Missing skill source at {SOURCE}")
        files, version = read_tree(SOURCE, expected=SKILL_FILES), VERSION
        validate(files)
    if old:
        current = {name: data for name, data in old[0].items() if name != BACKUP}
        if (files, version) == (current, old[1]):
            print(f"MailPilot {version} is current at {target}")
            return
        if action == "install":
            raise ValueError("Different version installed. Use update to replace it")
        files[BACKUP] = pack(*old)
    deploy(target, old, (files, version))
    print(f"Installed MailPilot {version} at {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Before rollback, stop monitoring, revoke newer grants, restore any temporary "
        "model selection and verify schedule removal. Older versions may use sender-only routing."))
    parser.add_argument("action", choices=["install", "update", "rollback", "doctor", "uninstall"])
    parser.add_argument("--dest", help="exact target path ending in mailpilot")
    args = parser.parse_args()
    try:
        run(args.action, args.dest)
    except (OSError, ValueError, SyntaxError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"MailPilot: {exc}\n")


if __name__ == "__main__":
    main()
