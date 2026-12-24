"""Admit Gmail connector envelopes and extract just the new message.

Use the untouched structuredContent from Gmail's full read. These functions
parse evidence supplied by Gmail. A JSON document from a correspondent is
never evidence of who sent it.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import stat
import sys
import time
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

from storage import protect_cache


_MAIL = re.compile(r"[a-z0-9.!#$%&'*+/=?^_{}|~-]{1,64}@[a-z0-9.-]{1,253}", re.ASCII | re.I)
_DISPLAY = re.compile(r'(?P<name>[^<>]*)<(?P<mail>[^<>]+)>')
_QUOTED_NAME = re.compile(r'"(?:[^"\\]|\\["\\])*"')
_ID = re.compile(r"[A-Za-z0-9_-]{1,256}", re.ASCII)
_CONTROL = re.compile(r"[\x00-\x08\x0a-\x1f\x7f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069]")
_CACHE_NAME = re.compile(r"mp-in-[0-9]{1,3}-([0-9a-f]{64})\.bin")
_MAX_BYTES = 50 * 1024 * 1024


def address(s: str) -> str:
    """Normalize one ordinary mailbox. Preserve dots and plus tags."""
    if not isinstance(s, str) or len(s) > 1024 or _CONTROL.search(s):
        raise ValueError("invalid address")
    s = s.strip()
    match = _DISPLAY.fullmatch(s)
    if match:
        # Some providers remove the quotes around a comma in a display name.
        # Normalize the display for ambiguity checks only. Route by the literal mailbox.
        name = unicodedata.normalize("NFKC", match["name"]).strip()
        if any(ch in name for ch in "@<>"):
            raise ValueError("ambiguous display name")
        if name and not _QUOTED_NAME.fullmatch(name):
            if any(ch in name for ch in '";:\\') or any(not x.strip() for x in name.split(",")):
                raise ValueError("ambiguous display name")
        s = match["mail"]
    if not _MAIL.fullmatch(s) or len(s) > 254:
        raise ValueError("expected a single email address")
    local, domain = s.lower().split("@")
    if local.startswith(".") or local.endswith(".") or ".." in local or "." not in domain:
        raise ValueError("invalid mailbox")
    for label in domain.split("."):
        if not 1 <= len(label) <= 63 or label.startswith("-") or label.endswith("-"):
            raise ValueError("invalid domain")
    return local + "@" + domain


def _headers(part: dict) -> dict[str, list[str]]:
    fields: dict[str, list[str]] = {}
    for h in part.get("headers") or []:
        key, value = h.get("name"), h.get("value")
        if not isinstance(key, str) or not re.fullmatch("[!-9;-~]+", key):
            raise ValueError("invalid header name")
        if not isinstance(value, str) or len(value) > 65536:
            raise ValueError("invalid header value")
        value = re.sub(r"\r?\n[ \t]+", " ", value).strip(" \t")
        if _CONTROL.search(value):
            raise ValueError("unsafe header characters")
        fields.setdefault(key.lower(), []).append(value)
    return fields


def _one(fields: dict, key: str) -> str:
    values = fields.get(key, [""])
    if len(values) != 1:
        raise ValueError(f"ambiguous {key} header")
    return values[0]


def direct_recipient(message: dict, *allowed: str) -> dict:
    """Require a single visible destination for a private reply."""
    fields = _headers(message["payload"])
    if {"cc", "bcc"}.intersection(fields) or address(_one(fields, "to")) not in allowed:
        raise ValueError("expected one direct recipient")
    return fields


def _authenticate(fields: dict, sender: str, require_direct=False) -> None:
    # Gmail adds the receiving hop's result above older hops. Do not search
    # later headers or trust ARC, the body, or a sender's own assertions.
    first = fields.get("authentication-results", [""])[0].lower()
    if len(first) > 8192:
        raise ValueError("oversized authentication results")
    # Strip comments before splitting so a semicolon in diagnostic text
    # cannot introduce a new result. Reject ambiguous syntax.
    for _ in range(5):
        first = re.sub(r"\([^()]*\)", " ", first)
        if "(" not in first:
            break
    # A quoted DKIM signature prefix can appear alongside the DMARC result.
    # Only a simple base64 token is unambiguous here.
    first = re.sub(r'(?<=\s)header\.b="[a-z0-9+/]{1,256}={0,2}"(?=\s|;|$)', "header.b=token", first)
    if any(c in first for c in '()"\\'):
        raise ValueError("ambiguous authentication results")
    server, *checks = [section.strip() for section in first.split(";")]
    if server != "mx.google.com":
        raise ValueError("missing Gmail authentication results")
    dmarc = [x for x in checks if re.match(r"dmarc\b", x)]
    if len(dmarc) != 1 or not re.match(r"dmarc\s*=\s*pass\s+", dmarc[0]):
        raise ValueError("Gmail DMARC pass required")
    domains = re.findall(r"(?:^|\s)header\.from\s*=\s*(\S+)", dmarc[0])
    if domains != [sender.split("@")[1]]:
        raise ValueError("From domain does not match DMARC result")
    if require_direct:
        for method in ("dkim", "spf"):
            rows = [x for x in checks if re.match(method + r"\b", x)]
            if len(rows) != 1 or not re.match(method + r"\s*=\s*pass(?:\s|$)", rows[0]):
                raise ValueError("direct verification requires SPF and DKIM passes")


def _identity(fields: dict, labels: list, mailbox: str) -> tuple[str, bool]:
    if not isinstance(labels, list) or set(labels) & {"SPAM", "TRASH", "DRAFT", "CHAT"}:
        raise ValueError("ineligible Gmail labels")
    sender = address(_one(fields, "from"))
    if ("sender" in fields and address(_one(fields, "sender")) != sender
            or any(key.startswith("resent-") for key in fields)):
        raise ValueError("relayed message")
    paths = fields.get("return-path", [])
    # Some direct replies have one identical trace field from each delivery hop.
    if len(paths) > 1 and not (len(paths) == 2 and paths[0] == paths[1]
                               and paths[0].lower() == f"<{sender}>"):
        raise ValueError("ambiguous return-path header")
    if ("auto-submitted" in fields and _one(fields, "auto-submitted").lower() != "no"
            or _one(fields, "precedence").lower() in {"bulk", "junk", "list", "auto_reply"}
            or "<>" in paths
            or sender.split("@")[0] in {"mailer-daemon", "postmaster"}
            or fields.keys() & {"x-autoreply", "x-autorespond", "x-auto-response-suppress",
                                "x-failed-recipients", "x-loop", "x-mailpilot", "list-id"}):
        raise ValueError("automatic response or delivery report")
    if sender == mailbox:
        if ("SENT" not in labels or address(_one(fields, "to")) != mailbox
                or "cc" in fields or "bcc" in fields):
            raise ValueError("expected Gmail sent copy addressed only to self")
        return sender, True
    if "SENT" in labels:
        raise ValueError("outbound mail")
    _authenticate(fields, sender)
    return sender, False


class _HTMLReply(HTMLParser):
    """Keep visible text above common HTML quote and signature boundaries."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fragments: list[str] = []
        self.done = False
        self.hidden: str | None = None

    def handle_starttag(self, tag, attrs):
        if self.hidden or self.done:
            return
        attr = dict(attrs)
        names = ((attr.get("class") or "") + " " + (attr.get("id") or "")).lower()
        tags = {name.removeprefix("x_") for name in names.split()}
        if tag == "blockquote" or tags & {
            "gmail_quote", "gmail_quote_container", "gmail_attr", "gmail_signature",
            "gmail_signature_prefix", "gmail_extra", "yahoo_quoted",
            "moz-cite-prefix", "moz-signature", "divrplyfwdmsg", "appendonsend",
            "qqmailquote", "qqmail_quote", "qqmail_signature", "mailcontentcontainer",
            "isforwardcontent", "divneteasemailcard", "divneteasemailquote",
            "netease-quote", "netease-signature", "netease-mailmaster-reply-quote",
        }:
            self.done = True
        elif tag in {"style", "script", "head", "template", "noscript"}:
            self.hidden = tag
        elif "hidden" in attr or re.search(r"(?:display\s*:\s*none|visibility\s*:\s*hidden)",
                                           attr.get("style") or "", re.I):
            self.done = True
        elif tag in {"div", "br", "li", "p", "pre", "tr", "hr", "section"}:
            self.fragments.append("\n")

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None
        elif tag in {"div", "li", "p", "pre", "tr", "section"} and not self.done and not self.hidden:
            self.fragments.append("\n")

    def handle_data(self, data):
        if not self.hidden and not self.done:
            self.fragments.append(data)


_BOUNDARY = re.compile(
    r"^(?:>+|＞+|--\s*$|[-_]{5,}\s*$|(?:[-_—]+\s*)?(?:original message|forwarded message|"
    r"begin forwarded message|原始邮件|原始郵件|原邮件|转发邮件|转发的邮件|メール転送|weitergeleitete nachricht)"
    r"|(?:发件人|發件人|寄件人|寄件者|差出人|from|von|de|expéditeur)\s*[:：]"
    r"|sent from (?:my\b|netease\b|qq\s?mail\b)|get outlook for\b|发自我的|从我的.{0,100}发送|来自手机|"
    r"(?:来自|发自)\s*(?:手机\s*)?(?:QQ\s*邮箱|网易邮箱大师|网易\s*(?:163|126)\s*邮箱)|"
    r"iPhoneから送信|(?:发自|由).{0,60}(?:邮箱|客户端).{0,20}发送)",
    re.I,
)
_WROTE = re.compile(
    r"^(?:on\b.{0,1024}\bwrote|(?:在|于|於|20\d\d|[^<>]{0,512}<[^<>]{1,256}>).{0,512}(?:写道|寫道)|"
    r".{0,512}(?:さんは書きました|a écrit|escribió|schreef)|am .{1,512}schrieb.{1,200})\s*[:：]$",
    re.I,
)


def _reply(text: str) -> str:
    lines = text.replace("\u00a0", " ").splitlines()
    kept = []
    for index, line in enumerate(lines):
        clean = line.strip()
        if clean:
            if _BOUNDARY.match(clean) or _WROTE.match(clean):
                break
            if re.match(r"^(?:on\s|[在于於]|20\d\d|[^<>]{0,512}<[^<>@]+@[^<>]+>)", clean, re.I):
                # Gmail and mobile clients may wrap a single attribution across lines.
                attribution = clean
                for fragment in lines[index + 1:index + 3]:
                    fragment = fragment.strip()
                    if not fragment or _BOUNDARY.match(fragment):
                        break
                    if _WROTE.match(fragment) and not fragment.startswith("<"):
                        break
                    attribution += " " + fragment
                    if _WROTE.match(attribution):
                        break
                if _WROTE.match(attribution):
                    break
        if clean or (kept and kept[-1]):
            kept.append(line.rstrip())
    return "\n".join(kept).strip()


def _extract(part: dict, attachments: list, depth: int = 0) -> tuple[str, str]:
    if depth > 16 or len(attachments) > 250:
        raise ValueError("oversized MIME tree")
    kind = (part.get("mime_type") or "").lower().split(";")[0].strip()
    if not re.fullmatch(r"[\w.+-]+/[\w.+-]+", kind, re.ASCII):
        raise ValueError("missing MIME type")
    body = part.get("body") or {}
    disposition = _one(_headers(part), "content-disposition").split(";")[0].lower().strip()
    name = part.get("filename") or ""
    if kind in {"multipart/report", "message/delivery-status", "message/disposition-notification"}:
        raise ValueError("mail report")
    if name or disposition == "attachment" or kind == "message/rfc822" or (
            not kind.startswith("multipart/") and kind not in {"text/plain", "text/html"}):
        if not isinstance(name, str) or _CONTROL.search(name):
            raise ValueError("invalid attachment metadata")
        metadata = {
            "filename": name, "attachment_id": body.get("attachment_id"),
            "part_id": part.get("part_id"), "size_bytes": body.get("size"),
            "mime_type": kind,
            "read_attachment_supported": part.get("read_attachment_supported") is True,
        }
        attachments.append((metadata, body))
        return "", ""
    if kind.startswith("multipart/"):
        preferred = ("", "")
        for sub in part.get("parts") or []:
            candidate = _extract(sub, attachments, depth + 1)
            if not preferred[0] or kind == "multipart/alternative" and candidate[0] == "text/plain":
                preferred = candidate
        return preferred
    text = body.get("content")
    if not isinstance(text, str) or len(text) > 1_000_000:
        raise ValueError("missing or oversized MIME text")
    if kind == "text/html":
        parser = _HTMLReply()
        parser.feed(text)
        parser.close()
        text = "".join(parser.fragments)
    return kind, _reply(text)


def verify(message: dict, mailbox: str) -> dict:
    """Validate Gmail metadata and return a candidate for the grant check."""
    return _inspect(message, mailbox, [])


def _inspect(message: dict, mailbox: str, parts: list) -> dict:
    try:
        mid, thread = message["id"], message["thread_id"]
        if not _ID.fullmatch(mid) or not _ID.fullmatch(thread):
            raise ValueError("invalid Gmail message or thread ID")
        timestamp = message["internal_date"]
        if not re.fullmatch("[0-9]{1,15}", str(timestamp)) or int(timestamp) < 1000:
            raise ValueError("invalid Gmail timestamp")
        payload = message["payload"]
        fields = _headers(payload)
        sender, sent = _identity(fields, message["label_ids"], address(mailbox))
        subject = _one(fields, "subject")
        if re.match(r"^(?:auto(?:matic)?[ -]?reply|out of office|自动回复|自動回覆|不在通知)\b", subject, re.I):
            raise ValueError("automatic reply")
        _, text = _extract(payload, parts)
        if not text and not parts:
            raise ValueError("no new text or attachments")
        if sent and (text.startswith("[MailPilot]") or "MailPilot · Codex" in text.splitlines()):
            raise ValueError("MailPilot self-delivery")
        return {
            "id": mid, "thread": thread, "time": int(timestamp) // 1000, "sender": sender,
            "subject": subject, "text": text, "attachments": [meta for meta, _ in parts], "sent": sent,
        }
    except (KeyError, AttributeError, TypeError, OverflowError, RecursionError, AssertionError) as exc:
        raise ValueError("malformed Gmail full message") from exc


def attachment(message: dict, mailbox: str, admitted: dict, index: int, download=None) -> dict:
    """Resolve a fresh Gmail download token or check the corresponding connector result.

    Use the authorized ledger mail record and the same full read for both steps.
    Attachment IDs can change on a subsequent read. Never resolve from a name alone.
    """
    current = verify(message, mailbox)
    if not isinstance(admitted, dict) or any(
            admitted.get(k) != current[k] for k in ("id", "thread", "sender", "time", "sent")):
        raise ValueError("different Gmail message")
    if admitted.get("state") != "accepted":
        raise ValueError("expected an accepted mail record")
    before, parts = admitted.get("attachments"), current["attachments"]
    if (not isinstance(before, list) or not all(isinstance(item, dict) for item in before)
            or len(before) != len(parts) or type(index) is not int or not 0 <= index < len(parts)):
        raise ValueError("invalid attachment sequence")
    old, part = before[index], parts[index]
    if not part["read_attachment_supported"] or old.get("read_attachment_supported") is not True:
        raise ValueError("attachment download unavailable")
    position, name, size = part["part_id"], part["filename"], part["size_bytes"]
    if (not isinstance(position, str) or not position.strip() or _CONTROL.search(position)
            or not name.strip() or type(size) is not int
            or not 0 <= size <= _MAX_BYTES or type(old.get("size_bytes")) is not int
            or any(old.get(k) != part[k] for k in ("part_id", "filename", "mime_type", "size_bytes"))
            or any(sum(p.get("part_id") == position for p in group) != 1 for group in (before, parts))):
        raise ValueError("ambiguous or changed MIME attachment")

    token = part["attachment_id"]
    if token is not None and (not isinstance(token, str) or _CONTROL.search(token)):
        raise ValueError("invalid attachment ID")
    request = {"message_id": current["id"]}
    if not token or "..." in token or "…" in token or "[truncated]" in token.lower():
        if any(sum(p.get("filename") == name for p in group) != 1 for group in (before, parts)):
            raise ValueError("ambiguous attachment filename")
        request["filename"] = name
    else:
        if any(c.isspace() for c in token) or sum(p["attachment_id"] == token for p in parts) != 1:
            raise ValueError("ambiguous attachment ID")
        request["attachment_id"] = token
    if download is None:
        return request

    if (not isinstance(download, dict) or download.get("message_id") != current["id"]
            or download.get("part_id", position) != position
            or download.get("filename") != name or type(download.get("size_bytes")) is not int
            or download["size_bytes"] != size or not isinstance(download.get("mime_type"), str)
            or download["mime_type"].split(";")[0].strip().lower() != part["mime_type"]
            or ("attachment_id" in request and download.get("attachment_id") != token)):
        raise ValueError("download does not match the selected attachment")
    returned = download.get("attachment_id")
    if returned is not None and (not isinstance(returned, str) or not returned.strip()
                                 or _CONTROL.search(returned)
                                 or any(p["attachment_id"] == returned for p in parts if p is not part)):
        raise ValueError("ambiguous downloaded attachment ID")
    return {"message_id": current["id"], "index": index, "part_id": position,
            "filename": name, "mime_type": part["mime_type"], "size_bytes": size,
            "metadata_verified": True, "content_truncated": download.get("content_truncated") is not False}


def _cache(root: Path, mid: str, create: bool) -> Path:
    if not _ID.fullmatch(mid) or re.fullmatch(r"con|nul|aux|prn|(?:com|lpt)[0-9]", mid, re.I):
        raise ValueError("invalid attachment group")
    folder = root
    for component in (".codex-mail", "inbox", mid):
        folder = folder / component
        if create:
            folder.mkdir(mode=0o700, exist_ok=True)
        meta = folder.lstat()
        if (not stat.S_ISDIR(meta.st_mode)
                or getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("expected a local attachment directory")
        if create and component == ".codex-mail":
            protect_cache(folder)
    return folder


def _local(path: Path) -> bytes:
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > _MAX_BYTES
            or getattr(before, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("expected a single regular attachment within the 50 MiB limit")
    with path.open("rb") as stream:
        if not os.path.samestat(os.fstat(stream.fileno()), before):
            raise ValueError("attachment replaced")
        content = stream.read(_MAX_BYTES + 1)
        if len(content) != before.st_size:
            raise ValueError("attachment size changed")
        return content


def save(message, mailbox, root, index, source=None):
    """After authorization, quarantine one MIME attachment without using its filename."""
    parts: list = []
    item = _inspect(message, mailbox, parts)
    if type(index) is not int or not 0 <= index < len(parts):
        raise ValueError("invalid attachment index")
    meta, body = parts[index]
    encoded = body.get("base64_url_content")
    mode = "original"
    if source is not None:
        if not meta["read_attachment_supported"]:
            raise ValueError("connector did not advertise a downloadable attachment")
        data = _local(Path(source))
    elif isinstance(encoded, str):
        if len(encoded) > (_MAX_BYTES + 2) * 4 // 3:
            raise ValueError("oversized attachment")
        data = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
    elif meta["mime_type"].startswith("text/") and isinstance(body.get("content"), str):
        mode = "decoded-utf8"
        data = body["content"].encode("utf-8")
    else:
        raise ValueError("no inline attachment bytes, retrieve the original via the Gmail connector")
    if len(data) > _MAX_BYTES or (mode == "original" and meta["size_bytes"] not in (None, len(data))):
        raise ValueError("unexpected attachment size")
    root = Path(root).resolve(strict=True)
    digest = hashlib.sha256(data).hexdigest()
    path = _cache(root, item["id"], True) / f"mp-in-{index}-{digest}.bin"
    try:
        with path.open("xb") as output:
            output.write(data)
    except FileExistsError:
        if _local(path) != data:
            raise ValueError("unexpected attachment cache contents")
    return {"id": item["id"], "index": index, "path": path.relative_to(root).as_posix(),
            "size": len(data), "sha256": digest, "mode": mode}


def cleanup(root, eligible_ids, days, active=()):
    """Remove unchanged, old cache files belonging to explicitly completed message IDs."""
    if type(days) is not int or days < 1 or isinstance(eligible_ids, str) or isinstance(active, str):
        raise ValueError("expected lists of message IDs and a positive retention period")
    root = Path(root).resolve(strict=True)
    cutoff = time.time() - days * 86400
    keep = {mid.casefold() for mid in active}
    removed = []
    for mid in set(eligible_ids):
        if mid.casefold() in keep:
            continue
        try:
            folder = _cache(root, mid, False)
        except FileNotFoundError:
            continue
        for path in folder.iterdir():
            match = _CACHE_NAME.fullmatch(path.name)
            if not match:
                continue
            try:
                before = path.lstat()
                if before.st_mtime >= cutoff or hashlib.sha256(_local(path)).hexdigest() != match[1]:
                    continue
                after = path.lstat()
                if not os.path.samestat(before, after) or before.st_mtime_ns != after.st_mtime_ns:
                    continue
                path.unlink()
                removed.append(path.relative_to(root).as_posix())
            except (FileNotFoundError, ValueError):
                continue
    return sorted(removed)


def main():
    parser = argparse.ArgumentParser(description="Review Gmail full messages and manage attachment cache")
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "save", "attachment"):
        command = commands.add_parser(action)
        command.add_argument("message", help="UTF-8 full structuredContent JSON file or - for stdin")
        command.add_argument("--mailbox", required=True, help="Connected Gmail primary address")
        if action in ("save", "attachment"):
            command.add_argument("--index", type=int, required=True, help="Zero-based attachment index")
        if action == "attachment":
            command.add_argument("--admitted", type=Path, required=True, help="Accepted ledger mail JSON")
            command.add_argument("--download", type=Path, help="Gmail read_attachment structuredContent JSON")
        if action == "save":
            command.add_argument("--root", default=".")
            command.add_argument("--source", help="Connector-provided local original for this attachment")
    clean = commands.add_parser("cleanup")
    clean.add_argument("--root", default=".")
    clean.add_argument("--eligible", nargs="+", required=True, help="Completed message IDs only")
    clean.add_argument("--active", nargs="*", default=[], help="Message IDs to keep")
    clean.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    try:
        if args.action == "cleanup":
            result = cleanup(args.root, args.eligible, args.days, args.active)
        else:
            raw = sys.stdin.buffer.read() if args.message == "-" else Path(args.message).read_bytes()
            message = json.loads(raw.decode("utf-8-sig"))
            if args.action == "verify":
                result = verify(message, args.mailbox)
            elif args.action == "attachment":
                admitted = json.loads(args.admitted.read_bytes())
                if args.download:
                    download = json.loads(args.download.read_bytes())
                    if not isinstance(download, dict):
                        raise ValueError("expected a connector response")
                else:
                    download = None
                result = attachment(message, args.mailbox, admitted, args.index, download)
            else:
                result = save(message, args.mailbox, args.root, args.index, args.source)
    except (ValueError, OSError, TypeError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
