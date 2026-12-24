"""Render Gmail alternatives and freeze explicitly selected deliverables locally."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import stat
import sys
import tempfile
import unicodedata
import zipfile
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

from storage import protect_cache


LABELS = {
    "en": {
        "welcome": "Invitation", "ack": "Received", "question": "Question",
        "progress": "Progress", "delivery": "Delivery", "summary": "Collaboration summary",
        "reminder": "Reminder", "approval": "Approval needed", "status": "Status",
        "reply": "Reply", "error": "Action needed", "files": "Attachments",
        "links": "Shared files", "options": "Options", "model": "Model",
        "effort": "Reasoning", "device": "Device", "unknown": "Unverified",
        "hint": "Reply to this email to continue.", "version": "Version",
        "resend": "Requested files", "part": "Email", "guide": "How to take part",
        "welcome_hint": "Reply in this thread. Write above the quoted text.",
        "delivery_hint": "Reply with /files to see the versions shared with you.",
        "expiry": "Access ends soon", "stats": "Project activity",
        "received": "Messages received", "done": "Tasks completed",
        "sent_files": "Attachments sent", "approvals": "Awaiting approval",
    },
    "zh": {
        "welcome": "协作邀请", "ack": "已收到", "question": "请确认",
        "progress": "进度更新", "delivery": "成果交付", "summary": "协作总结",
        "reminder": "待确认提醒", "approval": "需要审批", "status": "任务状态",
        "reply": "回复", "error": "需要处理", "files": "随信附件",
        "links": "共享文件", "options": "可选方案", "model": "模型",
        "effort": "推理强度", "device": "设备", "unknown": "未核实",
        "hint": "直接回复这封邮件即可继续交流。", "version": "版本",
        "resend": "重发文件", "part": "邮件", "guide": "如何参与",
        "welcome_hint": "请直接回复本邮件，把新内容写在引用上方。",
        "delivery_hint": "回复 /files 可查看已发给你的文件版本。",
        "expiry": "协作授权即将到期", "stats": "项目概况",
        "received": "收到邮件", "done": "完成任务",
        "sent_files": "已发附件", "approvals": "等待审批",
    },
}
KINDS = ("welcome", "ack", "question", "progress", "delivery", "summary",
         "reminder", "approval", "status", "reply", "error")
STAMP = "MailPilot · Codex"
TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
LIMIT = 18 * 1024**2


def _deadline(end):
    """Display the host's local cutoff with its offset at the time of expiry."""
    if type(end) is not int or end <= 0:
        raise ValueError("Expected a Unix timestamp for the cutoff")
    try:
        local = datetime.fromtimestamp(end, timezone.utc).astimezone()
    except (OverflowError, OSError, ValueError) as exc:
        raise ValueError("Invalid cutoff time") from exc
    offset = local.strftime("%z")
    return f"{local:%Y-%m-%d %H:%M:%S} (UTC{offset[:3]}:{offset[3:]})"


def _welcome_lines(data, zh):
    """Use only the recipient's own grant. Internal rules stay in the ledger."""
    level = data["level"]
    if type(level) is not int or level not in (1, 2, 3, 4):
        raise ValueError("Invalid invitation level")
    if data.get("control"):
        if level != 4:
            raise ValueError("Only an owner can use a control mailbox")
        yield ("此邮箱用于审批和接收项目汇报。请按审批邮件中的说明回复。"
               if zh else "Use this mailbox for approvals and reports. Follow the instructions in each approval email.")
    else:
        roles = {
            1: ("你可以补充资料、回答问题和提出修改意见。",
                "You can send reference files, answer questions and give feedback."),
            2: ("你可以要求修改或导出约定的成果。",
                "You can request edits or exports of the agreed work."),
            3: ("你可以在约定范围内新增任务、修改成果和调整优先级。",
                "You can add tasks, revise files and set priorities within the agreed scope."),
            4: ("你可以直接描述任务或附上资料，回复 /status 查看进度。",
                "Describe the task or attach materials. Reply with /status to check progress."),
        }
        yield roles[level][0 if zh else 1]
        if level < 4:
            if level == 2 and data.get("approval") != "each":
                yield ("新增任务需要项目主人批准。" if zh else "New tasks need the owner's approval.")
            if data.get("approval") == "each":
                yield ("每项工作开始前都需要项目主人批准。"
                       if zh else "The owner must approve each task before work begins.")
            elif data.get("approval") == "delivery":
                yield ("项目主人会先审核回复和交付文件。"
                       if zh else "The owner reviews replies and files before delivery.")
            yield ("回复 /status 查看进度，或回复 /permissions 查看权限。"
                   if zh else "Reply with /status for progress or /permissions for your access details.")
        else:
            yield ("回复 /models 查看模型和推理强度选项。"
                   if zh else "Reply with /models to see model and reasoning options.")
    if data.get("end") is not None:
        when = _deadline(data["end"])
        yield f"授权截止时间为 {when}。" if zh else f"Access ends at {when}."


def _expiry_text(data, zh):
    when = _deadline(data.get("end"))
    if data.get("control"):
        return (f"此邮箱的审批授权将在 {when} 结束。"
                if zh else f"Approval access for this mailbox ends at {when}.")
    cutoff = (f"本次协作将在 {when} 停止接收新请求。"
              if zh else f"New requests close at {when}. ")
    grace = data.get("grace")
    if grace is None:
        return cutoff + ("已接收的任务将继续处理。" if zh else "Work already accepted will continue.")
    if type(grace) is not int or grace < 0:
        raise ValueError("Expected a nonnegative grace period in minutes")
    if grace == 0:
        return cutoff + ("未完成的任务也会在此时停止。" if zh else "Unfinished tasks will stop at that time.")
    return cutoff + (f"已接收的任务最多再处理 {grace} 分钟。" if zh
                     else f"Accepted work may continue for up to {grace} more minute{'s' if grace != 1 else ''}.")


def _version(data, labels):
    version = _line(data["version"])
    if not re.fullmatch(r"v[1-9]\d*", version, flags=re.ASCII):
        raise ValueError("Expected a public version such as v2")
    version = f"{_line(labels['version'])} {version}" if "version" in labels else version
    batch, total = data.get("batch", 0), data.get("total", 1)
    if type(batch) is not int or type(total) is not int or not 0 <= batch < total:
        raise ValueError("Invalid email batch")
    if total > 1:
        part = f"{_line(labels['part'])} " if "part" in labels else ""
        version += f" · {part}{batch + 1}/{total}"
    return version


def _line(value):
    if not isinstance(value, str) or not value.strip() or re.search(r"[\x00-\x1f\x7f]", value):
        raise ValueError("Expected a nonempty line of text")
    return value.strip()


def _html(value):
    return "<br>".join(map(escape, str(value).splitlines()))


def _list(values):
    if not isinstance(values, list):
        raise ValueError("Expected a list")
    return values


def _link(url):
    url = _line(url)
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc not in {"drive.google.com", "docs.google.com"}
            or re.search(r"[\s\\]", url)):
        raise ValueError("Expected a Google Drive or Docs HTTPS link")
    return url


def render(data: dict) -> dict:
    """Render one recipient's localized message. No raw HTML or local paths."""
    kind = data.get("kind", "reply")
    lang = data.get("lang", "en")
    if (kind not in KINDS or not isinstance(lang, str)
            or not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]+)*", lang)):
        raise ValueError("Invalid message kind or language tag")
    language = lang.lower().split("-")[0]
    built_in = language in LABELS
    zh = language == "zh"
    labels = dict(LABELS.get(language, {}))
    labels.update(data.get("labels", {}))

    def label(key):
        if key not in labels:
            raise ValueError("Missing translated label: " + key)
        return _line(labels[key])

    expiry = kind == "status" and data.get("expiry")
    resend = kind == "reply" and data.get("version")
    category = "expiry" if expiry else "resend" if resend else kind
    category = label(category if category in labels else kind)
    title = _line(data.get("title") or category)
    project = _line(data["project"])
    task = _line(data["task"]) if data.get("task") else ""
    version = _version(data, labels) if (kind == "delivery" or resend) and data.get("version") else ""
    context = " · ".join(filter(None, [project, task, version]))
    subject = _line(data.get("subject") or f"[MailPilot] {context} · {title}")
    body = data.get("body", "")
    if not isinstance(body, str):
        raise ValueError("Expected a text body")
    if expiry and not body.strip():
        if not built_in:
            raise ValueError("Provide a translated expiry message")
        body = _expiry_text(data, zh)
    if "hint" in data:
        hint = data["hint"]
    elif expiry or kind == "summary":
        hint = ""
    elif kind == "welcome" and "welcome_hint" in labels:
        hint = label("welcome_hint")
    elif version and (data.get("files") or data.get("links")) and "delivery_hint" in labels:
        hint = label("delivery_hint")
    else:
        hint = label("hint")
    if not isinstance(hint, str):
        raise ValueError("Expected a text hint")
    footer = []
    for key in ("model", "effort", "device"):
        if key == "device" and not data.get(key):
            continue
        value = _line(data[key]) if data.get(key) else label("unknown")
        footer.append(f"{label(key)}  {value}")
    plain = [context, title, body]
    blocks = []

    def group(heading, rows):
        rows = list(rows)
        if not rows:
            return
        plain.append(heading + "\n" + "\n".join(x for x, _ in rows))
        blocks.append(
            '<div style="border-top:1px solid #dce4eb;margin-top:20px;padding-top:14px">'
            f'<b style="color:#116650;font-size:15px">{escape(heading)}</b>'
            + "".join(f'<div style="margin:7px 0;line-height:1.55;word-wrap:break-word;overflow-wrap:anywhere">{html}</div>'
                      for _, html in rows) + "</div>")

    if kind == "welcome" and built_in and data.get("level") is not None and data.get("guide", True):
        group(label("guide"), ((line, _html(line)) for line in _welcome_lines(data, zh)))
    if kind == "summary" and data.get("counts") is not None:
        counts = data["counts"]
        if data.get("level") != 4 or not isinstance(counts, dict):
            raise ValueError("Project counts require a private owner summary")
        rows = []
        for key in ("received", "done", "files", "approvals"):
            if key not in counts:
                continue
            value = counts[key]
            if type(value) is not int or value < 0:
                raise ValueError("Expected a nonnegative summary count")
            name = label("sent_files" if key == "files" else key)
            rows.append((f"{name}  {value}", f'{escape(name)} &nbsp;<b>{value}</b>'))
        if rows:
            group(label("stats"), rows)
    for section in _list(data.get("sections", [])):
        lines = _list(section["lines"])
        group(_line(section["heading"]), ((_line(t), _html(t)) for t in lines))
    for key in ("options", "files", "links"):
        rows = []
        for i, item in enumerate(_list(data.get(key, []))):
            if key == "options":
                if i >= 26:
                    raise ValueError("Too many options")
                marker = chr(65 + i)
                rows.append((f"{marker}. {_line(item)}",
                             f'<b style="color:#116650">{marker}.</b> {_html(item)}'))
                continue
            name = _line(item["name"])
            if re.search(r"[\\/:]", name):
                raise ValueError("Expected a display name, not a file path")
            if key == "links":
                url = _link(item["url"])
                rows.append((f"{name}  {url}",
                             f'<a style="color:#125e98" href="{escape(url)}">{escape(name)}</a>'))
            else:
                size = int(item["size"])
                if size < 0:
                    raise ValueError("Expected a nonnegative file size")
                suffix = (f"{size / 1024**2:.1f} MB" if size >= 1024**2 else
                          f"{size / 1024:.1f} KB" if size >= 1024 else f"{size} B")
                rows.append((f"{name}  {suffix}", f'{escape(name)} '
                             f'<span style="font-size:13px;color:#546b7a"> · {suffix}</span>'))
        if rows:
            group(label(key), rows)
    footer_line = " · ".join(footer)
    plain.extend([hint, footer_line, STAMP])
    compact = data.get("compact", kind in {"ack", "reply", "status"})
    path = TEMPLATES / ("compact.html" if compact else "message.html")
    source = path.read_text(encoding="utf-8")
    html = Template(source).substitute(
        lang=lang, subject=escape(subject), category=escape(category),
        context=escape(context), title=escape(title), body=_html(body),
        hint=_html(hint), details="".join(blocks),
        footer=f'{escape(footer_line)}<div>{STAMP}</div>')
    return {"subject": subject, "html": html,
            "text": "\n\n".join(part for part in plain if part)}


# Filenames are preflight filters. Contents and recipient scope still need review.
PRIVATE = re.compile(
    r"(^|[-_. ])(passwords?|passwd|private[-_ ]?keys?|secrets?|api[-_ ]?keys?|"
    r"credentials?|tokens?|oauth|auth|cookies?|id_rsa|id_ed25519|wallet|keystore)(?=$|[-_. ])",
    re.I,
)
BLOCKED = {
    "bat", "cmd", "com", "exe", "dll", "scr", "msi", "msp", "pif", "hta", "ps1",
    "vbs", "vbe", "jse", "wsf", "wsh", "lnk", "url", "reg", "jar", "iso", "dmg",
    "app", "command", "desktop", "gadget", "chm", "scf", "cpl", "pem", "p12", "pfx",
    "kdbx", "key", "der", "ppk", "env", "db", "sqlite", "sqlite3", "log", "tmp", "bak",
    "7z", "gz", "rar", "tgz", "tar", "bz2", "xz", "zst", "docm", "xlsm", "pptm",
}
CONTAINERS = {"docx", "xlsx", "pptx", "odt", "ods", "odp", "epub"}


def _part(part):
    value = unicodedata.normalize("NFKC", part).casefold()
    if (not value or value.startswith((".", " ")) or value.endswith((" ", "."))
            or re.search(r'[<>:"/\\|?*\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]', value)
            or value.split(".")[0] in {"con", "nul", "aux", "prn", "clock$"}
            or re.match(r"^(?:com|lpt)[0-9](?:\.|$)", value)
            or PRIVATE.search(value) or value in {"node_modules", "__pycache__", "vbaproject.bin"}
            or BLOCKED.intersection(value.split(".")[1:])):
        raise ValueError("Unsafe or private path element")


def _safe_stat(path, *, directory=False):
    meta = path.lstat()
    reparse = getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    expected = stat.S_ISDIR(meta.st_mode) if directory else (
        stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1)
    if reparse or not expected:
        raise ValueError("Expected a real directory or a single regular file")
    return meta


def _inside(root, path):
    item = Path(path)
    rel = item.relative_to(root) if item.is_absolute() else item
    if not rel.parts or rel.anchor or ".." in rel.parts:
        raise ValueError("Expected a path inside the project")
    for part in rel.parts:
        _part(part)
    result = root / rel
    if not result.resolve().is_relative_to(root):
        raise ValueError("Path leaves the project")
    return result


def _dirs(root, path, create=False):
    directory = root
    for part in path.relative_to(root).parts:
        directory = directory / part
        if create:
            directory.mkdir(mode=0o700, exist_ok=True)
        _safe_stat(directory, directory=True)


def _copy_hash(path, target=None):
    before = _safe_stat(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        if not os.path.samestat(os.fstat(stream.fileno()), before):
            raise ValueError("File replaced before reading")
        while block := stream.read(1024**2):
            digest.update(block)
            if target is not None:
                target.write(block)
        after = os.fstat(stream.fileno())
        if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
            raise ValueError("File changed while being read")
    return digest.hexdigest()


def sha256_file(path):
    return _copy_hash(Path(path))


def _screen(path):
    with path.open("rb") as stream:
        prefix = stream.read(4096)
    if prefix.startswith(b"SQLite format 3\x00"):
        raise ValueError("Private database cannot be attached")
    if prefix.startswith((b"MZ", b"\x7fELF", b"Rar!", b"7z\xbc\xaf\x27\x1c")) or (
            re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----", prefix)):
        raise ValueError("Executable, opaque archive or private key")
    if path.suffix.lower() == ".zip" or zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                member = info.filename.rstrip("/")
                if (info.flag_bits & 1 or stat.S_ISLNK(info.external_attr >> 16)
                        or member.lower().endswith(".zip")):
                    raise ValueError("Encrypted, linked or nested ZIP member")
                for part in member.split("/"):
                    if part == ".rels" and path.suffix.lower()[1:] in CONTAINERS:
                        continue
                    _part(part)


def _entry(root, path, digest=None):
    return {"name": path.name, "path": path.relative_to(root).as_posix(),
            "size": _safe_stat(path).st_size, "sha256": digest or sha256_file(path)}


def inspect_file(root, path):
    """Validate an original project file, excluding MailPilot state and credentials."""
    root = Path(root).resolve(strict=True)
    path = _inside(root, path)
    _dirs(root, path.parent)
    entry = _entry(root, path)
    _screen(path)
    return entry


def _version_dir(root, version, create=False):
    if not re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{12}", version):
        raise ValueError("Invalid version")
    base = root / ".codex-mail" / "deliveries"
    _dirs(root, base, create)
    if create:
        protect_cache(base.parent)
    folder = base / version
    if create:
        folder.mkdir(mode=0o700)
    _safe_stat(folder, directory=True)
    return folder


def _freeze(root, folder, files):
    names = set()
    rows = []
    for source in files:
        path = _inside(root, source)
        _dirs(root, path.parent)
        name = unicodedata.normalize("NFKC", path.name).casefold()
        if name in names:
            raise ValueError("Duplicate filename. Rename before delivery")
        names.add(name)
        target = folder / "files" / path.name
        with target.open("xb") as out:
            digest = _copy_hash(path, out)
        _screen(target)
        rows.append({**_entry(root, target, digest), "source": path.relative_to(root).as_posix()})
    return rows


def _parts(root, folder, item, limit):
    """Produce ordinary ZIP bytes in numbered parts; no executable reassembly helper."""
    package = folder / "parts" / (item["name"] + ".zip")
    with zipfile.ZipFile(package, "x", zipfile.ZIP_DEFLATED) as z:
        z.write(root / item["path"], item["name"])
    parts = []
    with package.open("rb") as stream:
        index = 1
        while (chunk := stream.read(limit)):
            part = package.with_name(package.name + f".{index:03d}")
            with part.open("xb") as out:
                out.write(chunk)
            parts.append(_entry(root, part))
            index += 1
    package.unlink()
    for item in parts:
        item["volumes"] = len(parts)
    return parts


def join(parts, dest, sha256, size):
    """Recover a single original in a new directory after verifying its size and hash."""
    if not re.fullmatch(r"[0-9a-f]{64}", sha256) or size < 0 or not parts:
        raise ValueError("Expected a file size and SHA-256 from the delivery")
    numbered = {}
    source = None
    for path in map(Path, parts):
        match = re.fullmatch(r"(.+)\.zip\.(\d{3,})", path.name)
        if not match or (source is not None and source != match[1]):
            raise ValueError("Expected one ZIP volume set")
        source, number = match[1], int(match[2])
        if number in numbered:
            raise ValueError("Duplicate part")
        numbered[number] = path
    _part(source)
    if sorted(numbered) != list(range(1, len(numbered) + 1)):
        raise ValueError("Missing part")
    folder = Path(dest)
    if folder.exists():
        raise FileExistsError("Choose a new destination directory")
    with tempfile.TemporaryFile() as raw, tempfile.TemporaryFile() as recovered:
        for index in sorted(numbered):
            _copy_hash(numbered[index], raw)
        with zipfile.ZipFile(raw) as z:
            members = z.infolist()
            if (len(members) != 1 or members[0].filename != source or members[0].file_size != size
                    or members[0].flag_bits & 1 or stat.S_ISLNK(members[0].external_attr >> 16)):
                raise ValueError("Invalid ZIP volume contents")
            digest = hashlib.sha256()
            with z.open(members[0]) as stream:
                while chunk := stream.read(1024**2):
                    digest.update(chunk)
                    recovered.write(chunk)
        if recovered.tell() != size or digest.hexdigest() != sha256:
            raise ValueError("Recovered bytes differ from the delivery")
        folder.mkdir(mode=0o700)
        target = folder / source
        recovered.seek(0)
        with target.open("xb") as out:
            shutil.copyfileobj(recovered, out)
        return _entry(folder, target)


def snapshot(root, files, *, limit=LIMIT, drive=False):
    """Freeze reviewed files, plan email batches, and record hashes before sending."""
    if not files or not isinstance(files, (list, tuple)) or not 1 <= limit <= LIMIT:
        raise ValueError("Select files and a positive message budget up to 18 MiB")
    root = Path(root).resolve(strict=True)
    version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + secrets.token_hex(6)
    folder = _version_dir(root, version, create=True)
    try:
        (folder / "files").mkdir()
        (folder / "parts").mkdir()
        rows = _freeze(root, folder, files)
        emails, cloud = [], []
        for item in rows:
            if item["size"] > limit and drive:
                cloud.append(item)
                continue
            send = [item] if item["size"] <= limit else _parts(root, folder, item, limit)
            for entry in send:
                if (not emails or len(emails[-1]) >= 30
                        or sum(x["size"] for x in emails[-1]) + entry["size"] > limit):
                    emails.append([])
                emails[-1].append(entry)
        manifest = {"version": version, "files": rows, "emails": emails, "drive": cloud}
        with (folder / "manifest.json").open("x", encoding="utf-8") as out:
            json.dump(manifest, out, ensure_ascii=False, indent=2)
        return manifest
    except BaseException:
        if folder.parent == root / ".codex-mail" / "deliveries" and folder.resolve() == folder:
            shutil.rmtree(folder)
        raise


def verify(root, version):
    """Recheck a frozen manifest and all byte streams before each delivery."""
    root = Path(root).resolve(strict=True)
    folder = _version_dir(root, version)
    path = folder / "manifest.json"
    _safe_stat(path)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["version"] != version:
        raise ValueError("Version mismatch")
    originals = {f["name"]: f for f in _list(manifest["files"])}
    if not originals or len(originals) != len(manifest["files"]):
        raise ValueError("Invalid file list")
    checked, routed, split = {}, set(), {}
    for batch, source in [(manifest["files"], True), (manifest["drive"], True),
                          *((mail, False) for mail in manifest["emails"])]:
        if not source and not batch:
            raise ValueError("Empty message in delivery")
        for item in _list(batch):
            _part(item["name"])
            target = folder / "files" / item["name"]
            if not source and item["path"] != target.relative_to(root).as_posix():
                target = folder / "parts" / item["name"]
                matched = re.fullmatch(r"(.+)\.zip\.(\d{3,})", item["name"])
                if not matched or matched[1] not in originals:
                    raise ValueError("Unlisted split file")
                split.setdefault(matched[1], []).append((int(matched[2]), item.get("volumes")))
            elif batch is not manifest["files"]:
                if item != originals.get(item["name"]) or item["name"] in routed:
                    raise ValueError("Unlisted or duplicate file")
                routed.add(item["name"])
            if target not in checked:
                _dirs(root, target.parent)
                checked[target] = _entry(root, target)
            if any(item[k] != v for k, v in checked[target].items()):
                raise ValueError("Frozen attachment changed")
    if routed.intersection(split) or routed.union(split) != set(originals):
        raise ValueError("Incomplete delivery")
    for sequence in split.values():
        if any(pair != (i, len(sequence)) for i, pair in enumerate(sequence, 1)):
            raise ValueError("Invalid volume sequence")
    return manifest


def restore(root, version, dest):
    """Copy the original bytes into a new project directory without overwriting files."""
    root = Path(root).resolve(strict=True)
    manifest = verify(root, version)
    directory = _inside(root, dest)
    _dirs(root, directory.parent, True)
    directory.mkdir(mode=0o700)
    restored = []
    for item in manifest["files"]:
        target = directory / item["name"]
        with target.open("xb") as out:
            digest = _copy_hash(root / item["path"], out)
        if digest != item["sha256"]:
            raise ValueError("Original changed during restore")
        restored.append(_entry(root, target, digest))
    return restored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    rendering = sub.add_parser("render", help="Return subject, HTML and plain text as JSON")
    rendering.add_argument("input", help="UTF-8 JSON file or - for standard input")
    joining = sub.add_parser("join", help="Reassemble numbered volumes in a new directory")
    joining.add_argument("dest")
    joining.add_argument("--parts", nargs="+", required=True)
    joining.add_argument("--sha256", required=True)
    joining.add_argument("--size", type=int, required=True)
    for name in ("inspect", "snapshot", "verify", "restore"):
        command = sub.add_parser(name)
        command.add_argument("--root", default=".")
        if name in {"inspect", "snapshot"}:
            command.add_argument("--files", nargs="+", required=True)
        else:
            command.add_argument("version")
        if name == "snapshot":
            command.add_argument("--limit", type=int, default=LIMIT, help="Raw attachment bytes")
            command.add_argument("--drive", action="store_true", help="Plan approved oversize files for Drive")
        if name == "restore":
            command.add_argument("dest")
    args = parser.parse_args()
    try:
        if args.action == "render":
            blob = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            result = render(json.loads(blob.decode("utf-8-sig")))
        elif args.action == "join":
            result = join(args.parts, args.dest, args.sha256, args.size)
        elif args.action == "inspect":
            result = [inspect_file(args.root, f) for f in args.files]
        elif args.action == "snapshot":
            result = snapshot(args.root, args.files, limit=args.limit, drive=args.drive)
        elif args.action == "verify":
            result = verify(args.root, args.version)
        else:
            result = restore(args.root, args.version, args.dest)
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
