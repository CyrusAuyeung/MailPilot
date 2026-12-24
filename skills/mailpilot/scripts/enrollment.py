"""Prove control of a separate owner inbox before creating a personal grant."""
import hashlib
import re
import secrets

from inbound import _authenticate, _one, address, direct_recipient, verify
from account import identity
from policy import require

_WITHHELD = "[one-time authentication code withheld]"


def _letter(code, chinese):
    if chinese:
        return "MailPilot 邮箱验证", (
            f"你的 MailPilot 邮箱验证码为 {code}，30 分钟内有效。\n\n"
            "请用收到这封信的邮箱直接回复，在引用上方单独写一行验证码。"
            "验证后还需回到 Codex 确认绑定。\n\n如果你没有发起验证，请忽略这封邮件。")
    return "MailPilot email verification", (
        f"Your MailPilot verification code is {code}. It expires in 30 minutes.\n\n"
        "Reply from this inbox with only the code above the quoted message. "
        "Then confirm the address in Codex.\n\nIgnore this email if you did not request it.")


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Enrollment:
    def check_mailbox(self, mailbox):
        """Bind an existing profile or pre-setup verification to its primary Gmail."""
        profile = self.get("config", "profile", True)
        if profile:
            matches = profile["mailbox"] == mailbox
        else:
            matches = all(row["mailbox"] == mailbox for row in self.rows("verification"))
        require(matches, "use a separate state home for a different Gmail account")
        return profile

    def begin_verify(self, mailbox, email, sending, profile_email, language="en"):
        """Desktop only. Reserve exactly one verification send before calling Gmail."""
        mailbox, email = address(mailbox), address(email)
        result = identity(sending, profile_email)
        require(result["mailbox"] == mailbox, "Gmail primary sender mismatch")
        require(email not in (mailbox, address(profile_email), *result["aliases"]),
                "choose a separate owner inbox")
        profile = self.check_mailbox(mailbox)
        if profile and self.rows("project"):
            require(profile["mailbox"] == mailbox and email in profile["owners"],
                    "use a separate state home for a different identity")
        previous = self.get("verification", email, True)
        require(not previous or previous["expires"] <= self.now, "verification already requested")
        code = secrets.token_hex(6).upper()
        subject, body = _letter(code, language.lower().split("-")[0] == "zh")
        v = dict(id=email, mailbox=mailbox, created=self.now, expires=self.now + 1800,
                 state="sending", subject=subject, digest=_digest(code), body_digest=_digest(body))
        self.put("verification", v)
        return dict(expires=v["expires"], send=dict(to=email, from_address=mailbox, subject=subject,
                    payload=dict(mime_type="text/plain", charset="utf-8", body=dict(content=body))))

    def _pending(self, email, state):
        v = self.get("verification", address(email))
        require(v["state"] == state and self.now < v["expires"], "verification expired or out of order")
        return v

    def verify_sent(self, email, message, receipt=None):
        """Record the original full Gmail Sent copy. Never retry an uncertain send."""
        v = self._pending(email, "sending")
        fields = direct_recipient(message, v["id"])
        part = message["payload"]
        body = part["body"]["content"]
        require(isinstance(body, str), "missing Sent copy body")
        body = body.replace("\r\n", "\n").rstrip("\n")
        sent_at = int(message["internal_date"]) // 1000
        mid, thread = message["id"], message["thread_id"]
        matched = _digest(body) == v["body_digest"]
        if receipt is not None:
            require(receipt["id"] == mid and receipt["thread_id"] == thread,
                    "Gmail send result differs from Sent copy")
            # The connector may hide our outgoing code. This only identifies the
            # outbound envelope. A hidden code never counts as a matching code.
            masked = _letter(_WITHHELD, v["subject"] == "MailPilot 邮箱验证")
            matched = matched or (v["subject"], body) == masked
        require("SENT" in message["label_ids"] and "DRAFT" not in message["label_ids"]
                and address(_one(fields, "from")) == v["mailbox"]
                and _one(fields, "subject") == v["subject"] and part["mime_type"] == "text/plain"
                and matched and v["created"] <= sent_at <= self.now + 60,
                "verification Sent copy does not match")
        require(mid and thread and not self.get("binding", thread, True),
                "verification needs its own Gmail thread")
        v.update(state="waiting", gmail_id=mid, thread=thread, sent_at=sent_at)
        self.put("verification", v)
        self.put("verification_thread", {"id": thread})
        return dict(state=v["state"], thread=thread, expires=v["expires"])

    def check_verify(self, email, message, sent=None):
        """A reply can prove mailbox control but cannot grant access or create work."""
        v = self._pending(email, "waiting")
        m = verify(message, v["mailbox"])
        fields = direct_recipient(message, v["mailbox"])
        require(not m["sent"] and m["sender"] == v["id"] and m["thread"] == v["thread"]
                and m["id"] != v["gmail_id"] and not m["attachments"]
                and v["sent_at"] <= m["time"] < v["expires"] and m["time"] <= self.now + 60,
                "expected a direct reply in the verification thread")
        method = "code"
        if m["text"].strip() == _WITHHELD:
            # This is a manual review of a direct reply, never a code match.
            require(sent and sent["id"] == v["gmail_id"] and sent["thread_id"] == v["thread"]
                    and "SENT" in sent["label_ids"], "original verification Sent copy required")
            original = direct_recipient(sent, v["id"])
            parent = _one(original, "message-id")
            require(address(_one(original, "from")) == v["mailbox"]
                    and re.fullmatch(r"<[^<>\s@]+@[^<>\s@]+>", parent)
                    and _one(fields, "in-reply-to") == parent and _one(fields, "references") == parent,
                    "reply must reference the exact verification letter")
            _authenticate(fields, v["id"], require_direct=True)
            method = "direct_reply"
        else:
            require(secrets.compare_digest(_digest(m["text"].strip()), v["digest"]),
                    "reply with the code alone above the quote")
        v.update(state="awaiting_desktop", reply=m["id"], method=method)
        v.pop("digest")
        v.pop("body_digest")
        self.put("verification", v)
        return dict(state=v["state"], email=v["id"], expires=v["expires"], method=method)

    def confirm_verify(self, email, mailbox, confirmed, method="code"):
        """Call only after the owner confirms this pair in the initiating desktop chat."""
        v = self._pending(email, "awaiting_desktop")
        require(confirmed is True and address(mailbox) == v["mailbox"], "desktop confirmation required")
        require(method == v["method"], "owner must explicitly approve the actual verification method")
        v.update(state="confirmed")
        self.put("verification", v)
        return self.put("verified_owner", dict(id=v["id"], mailbox=v["mailbox"], confirmed=self.now,
                                               method=method))
