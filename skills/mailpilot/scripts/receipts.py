"""Reconcile a frozen submission against a Gmail full Sent copy."""
import base64
from collections import Counter
from email.utils import getaddresses
import hashlib

from inbound import _headers, _one, address
from policy import require


def _parts(part):
    if part.get("filename") or not part.get("parts"):
        yield part
    else:
        for child in part["parts"]:
            yield from _parts(child)


def _normalize(value):
    return value.replace("\r\n", "\n").strip()


def _file_key(part):
    body = part["body"]
    encoded, text = body.get("base64_url_content"), body.get("content")
    if isinstance(encoded, str):
        data = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
    elif isinstance(text, str) and part["mime_type"].startswith("text/"):
        data = text.encode("utf-8")
    else:
        raise ValueError("inspect the downloadable Sent attachment before manual receipt")
    require(len(data) == body["size"], "wrong attachment size")
    return part["filename"], len(data), hashlib.sha256(data).hexdigest()


class Reconciliation:
    def reconcile(self, out, message, parent=None):
        """Match an actual Gmail full result. A mismatch keeps the reservation open."""
        o = self.get("out", out)
        require(o["state"] == "sending", "no pending submission")
        require("SENT" in message["label_ids"] and not {"DRAFT","TRASH","SPAM"}.intersection(
            message["label_ids"]), "expected Gmail Sent")
        stamp = int(message["internal_date"]) // 1000
        require(o["started"]-60 <= stamp <= self.now+60, "unexpected Gmail timestamp")
        h = _headers(message["payload"])
        require(address(_one(h,"from")) == self.profile()["sender"] and not {"cc","bcc"}.intersection(h),
                "wrong sender or additional recipients")
        dest = _one(h,"to")
        addresses = ([address(dest)] if len(o["to"]) == 1 else
                     [address(a) for _, a in getaddresses([dest])])
        require(Counter(addresses) == Counter(o["to"]), "recipient mismatch")
        expected = o["body"]["subject"]
        require(_one(h, "subject") in (expected, "Re: " + expected), "subject mismatch")
        m = self.get("mail", o["mail"]) if o["mail"] else None
        if o.get("parent_id") or (m and m["subject"]):
            require(parent and parent["id"] == (o.get("parent_id") or m["id"]) and
                    parent["thread_id"] == (o.get("parent_thread") or m["thread"]) == message["thread_id"],
                    "wrong reply thread")
            ref = _one(_headers(parent["payload"]), "message-id")
            require(ref and _one(h,"in-reply-to") == ref, "wrong reply parent")
        else:
            require(not _one(h,"in-reply-to"), "unexpected reply")
        parts = list(_parts(message["payload"]))
        files = Counter(_file_key(p) for p in parts if p.get("filename"))
        require(files == Counter((f["name"], f["size"], f["sha256"]) for f in o["files"]), "file mismatch")
        require(all(p.get("filename") or p.get("mime_type") in ("text/plain", "text/html")
                    for p in parts), "unexpected mail part")
        bodies = [(p["mime_type"], _normalize(p["body"].get("content") or ""))
                  for p in parts if not p.get("filename")]
        expected_parts = [("text/plain", _normalize(o["body"]["text"]))]
        if self.get("grant", o["grants"][0])["cfg"]["mail_style"] != "plain":
            expected_parts.append(("text/html", _normalize(o["body"]["html"])))
        require(bodies == expected_parts, "body changed or quoted, inspect Sent before manual receipt")
        return self.receipt(out, message["id"], message["thread_id"])
