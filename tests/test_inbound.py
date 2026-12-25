"""Synthetic Gmail messages for MailPilot. No account or network access."""
import base64
from copy import deepcopy
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "mailpilot" / "scripts"))
from inbound import address, attachment, cleanup, direct_recipient, save, verify  # noqa: E402


BOT = "mailpilot@example.org"
GUEST = "visitor+project@example.com"
AUTH = (
    "mx.google.com;\r\n"
    " dkim=pass header.i=@example.com;\r\n"
    " spf=pass (mx.google.com: domain accepted) smtp.mailfrom=visitor@example.com;\r\n"
    " dmarc=pass (p=NONE sp=NONE dis=NONE) header.from=example.com"
)


def envelope(text="首播改到周日 19:30。", *, sender=GUEST, labels=None, recipient=BOT, auth=AUTH,
             subject="Re: [MailPilot] Starfield Radio", headers=(), kind="text/plain"):
    fields = [("fRoM", sender), ("To", recipient), ("Subject", subject)]
    if auth is not None:
        fields.append(("Authentication-Results", auth))
    fields.extend(headers)
    return {
        "id": "G35-ab", "thread_id": "t42", "internal_date": "1798100010123",
        "snippet": "Do not route a truncated preview",
        "label_ids": ["INBOX"] if labels is None else labels,
        "payload": {
            "mime_type": kind, "body": {"content": text},
            "headers": [{"name": key, "value": value} for key, value in fields],
        },
    }


class InboxTest(unittest.TestCase):
    def candidate(self, *args, **kwargs):
        return verify(envelope(*args, **kwargs), BOT)

    def test_address_preserves_routing_and_rejects_more_than_one_mailbox(self):
        self.assertEqual(address('"Guest, Test" <First.Last+Project@EXAMPLE.ORG>'),
                         "first.last+project@example.org")
        self.assertEqual(address("小王 <a@example.net>"), "a@example.net")
        for bad in ("a@example.org,b@example.org", "a@example.org <b@example.org>",
                    "Test <a@example.org>; b@example.org", "<a@example.org> (b@example.org)",
                    "john..doe@example.org", "bad@-example.test", "user@host",
                    "x@example.org\nBcc: b@example.org", "a@b..test", "a@example.org:cmd", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                address(bad)

    def test_full_message_excludes_headers_and_preview_as_instructions(self):
        item = self.candidate(sender="Contact <Visitor+Project@example.com>",
                              headers=[("Reply-To", "other@example.org"),
                                       ("Date", "Sun, 10 Oct 1999 00:00:00 +0000")])
        self.assertEqual(item, {
            "id": "G35-ab", "thread": "t42", "sender": GUEST, "time": 1798100010,
            "subject": "Re: [MailPilot] Starfield Radio", "text": "首播改到周日 19:30。",
            "attachments": [], "sent": False,
        })
        self.assertEqual(self.candidate(labels=[])["sender"], GUEST)

    def test_single_visible_recipient_accepts_display_punctuation(self):
        for name in ('"Wang, Lin"', 'Wang, Lin', '王林，设计组', '"王林, \\"测试\\""',
                     '设计组', '「项目」王林'):
            with self.subTest(name=name):
                shown = f"{name} <{BOT.upper()}>"
                direct_recipient(envelope(recipient=shown), BOT)
                self.assertEqual(self.candidate(sender=f"{name} <{GUEST}>")["sender"], GUEST)
        for recipient in (f"A <{GUEST}>, B <{BOT}>", f'"{GUEST}" <{BOT}>', f",A <{BOT}>",
                          f"other＠example.org <{BOT}>", f"Name\u202e <{BOT}>", f'Bad" <{BOT}>',
                          f"{GUEST}, Name <{BOT}>", f"Team: Name <{BOT}>", f"Name <{GUEST}>"):
            with self.subTest(recipient=recipient), self.assertRaises(ValueError):
                direct_recipient(envelope(recipient=recipient), BOT)
        for header in ("Cc", "bcc", "TO"):
            with self.subTest(header=header), self.assertRaises(ValueError):
                direct_recipient(envelope(headers=[(header, GUEST)]), BOT)

    def test_missing_message_fields_are_not_reconstructed(self):
        for key in ("id", "thread_id", "internal_date", "label_ids", "payload"):
            msg = envelope()
            del msg[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(msg, BOT)
        for field, bad in (("id", "../path"), ("thread_id", ""), ("internal_date", "yesterday"),
                           ("payload", {"body": {"content": "bad"}}), ("label_ids", None)):
            with self.subTest(key=field), self.assertRaises(ValueError):
                verify({**envelope(), field: bad}, BOT)

    def test_origin_requires_gmail_pass_matching_from(self):
        for auth in (None, "example.org; dmarc=pass header.from=example.com",
                     "mx.google.com.other; dmarc=pass header.from=example.com",
                     "mx.google.com; dkim=pass header.d=example.com",
                     "mx.google.com; dmarc=pass header.from=example.com.attacker.tld",
                     "mx.google.com; dmarc=fail header.from=example.com",
                     "mx.google.com; dmarc=pass header.from=other.com header.from=example.com",
                     "mx.google.com; (example; dmarc=pass header.from=example.com)",
                     "mx.google.com; dmarc=fail; dmarc=pass header.from=example.com"):
            with self.subTest(auth=auth), self.assertRaises(ValueError):
                self.candidate(auth=auth, headers=[("ARC-Authentication-Results", AUTH)])

    def test_bad_first_auth_result_cannot_be_rescued_by_later_header(self):
        with self.assertRaises(ValueError):
            self.candidate(auth="mx.google.com; dmarc=fail header.from=example.com",
                           headers=[("Authentication-Results", AUTH)])

    def test_double_return_path_only_for_identical_direct_sender(self):
        direct = ("Return-Path", f"<{GUEST}>")
        other = ("Return-Path", "<other@example.com>")
        bounce = ("Return-Path", "<>")
        self.assertEqual(self.candidate(headers=[direct, direct])["sender"], GUEST)
        for headers in ([direct, other], [other, other], [direct, bounce], [bounce, bounce],
                        [direct, direct, direct], [bounce]):
            with self.assertRaises(ValueError):
                self.candidate(headers=headers)
        with self.assertRaises(ValueError):
            self.candidate(auth=None, headers=[direct, direct])

    def test_quoted_dkim_prefix_does_not_override_dmarc(self):
        auth = 'mx.google.com; dkim=pass header.b="Ab+e/fG1"; dmarc=pass header.from=example.com'
        self.assertEqual(self.candidate(auth=auth)["sender"], GUEST)
        for bad in (auth.replace("dmarc=pass", "dmarc=fail"),
                    auth.replace("Ab+e/fG1", "x; dmarc=pass header.from=example.com")):
            with self.assertRaises(ValueError):
                self.candidate(auth=bad)

    def test_ambiguous_or_automatic_mail_filtered(self):
        for pair in (("From", GUEST), ("Return-Path", "<>"), ("Sender", "other@example.org"),
                     ("Resent-To", BOT), ("Auto-Submitted", "auto-generated"),
                     ("X-Autoreply", "yes"), ("List-Id", "test"), ("Precedence", "bulk"),
                     ("Subject", "two"), ("X-Loop", "once"), ("X-MailPilot", "1")):
            with self.subTest(header=pair), self.assertRaises(ValueError):
                self.candidate(headers=[pair])
        for label in ("SENT", "DRAFT", "SPAM", "TRASH"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.candidate(labels=[label])
        self.assertTrue(self.candidate(headers=[("Auto-Submitted", "no")]))
        for kind in ("multipart/report", "message/delivery-status", "message/disposition-notification"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.candidate(kind=kind)
        for subject in ("自动回复：我不在", "Out of Office", "Automatic reply: Away"):
            with self.subTest(subject=subject), self.assertRaises(ValueError):
                self.candidate(subject=subject)

    def test_sent_self_mail_is_explicit_and_loop_safe(self):
        base = {"auth": None, "sender": BOT, "labels": ["SENT", "INBOX"]}
        self.assertTrue(self.candidate(**base)["sent"])
        for patch in ({"labels": ["INBOX"]}, {"recipient": GUEST},
                      {"recipient": BOT + "," + GUEST}, {"headers": [("Cc", GUEST)]},
                      {"text": "[MailPilot] Command received"}, {"text": "Done.\nMailPilot · Codex"}):
            with self.subTest(case=patch), self.assertRaises(ValueError):
                self.candidate(**{**base, **patch})
        reply = self.candidate("/status\n\nOn Mon, Someone wrote:\n[MailPilot] abc\nMailPilot · Codex", **base)
        self.assertEqual(reply["text"], "/status")

    def test_plain_quotes_and_signatures(self):
        for quoted in (
            "> /stop", "-----Original Message-----\n/invite", "-----转发邮件-----\n/stop",
            "On Monday, 10 Jan 2025 at 9:07 am Person\n<person@example.org> wrote:\n/revoke",
            "在 2025年1月1日，小王 <test@example.org> 写道：\n/shutdown",
            "发件人：助手\n/shutdown", "Sent from my iPhone\n/shutdown", "-- \n/shutdown",
            "Le 3 mars 2025, A a écrit :\n/shutdown", "发自我的 iPhone", "发自网易邮箱大师",
        ):
            with self.subTest(quoted=quoted):
                self.assertEqual(self.candidate("继续。\n\n" + quoted)["text"], "继续。")
        with self.assertRaises(ValueError):
            self.candidate("> /shutdown")

    def test_html_only_replies_ignore_inert_content_and_quotes(self):
        html = ('<html><head><title>title</title></head><body><p>A &amp; B</p>'
                '<script>/stop</script><div class="gmail_quote">/shutdown</div></body></html>')
        self.assertEqual(self.candidate(html, kind="text/html")["text"], "A & B")
        for quote in ('<blockquote>', '<div id="divRplyFwdMsg">', '<div class="gmail_signature">'):
            with self.subTest(mark=quote):
                self.assertEqual(self.candidate("go" + quote + "/invite", kind="text/html")["text"], "go")

    def test_mobile_attributions_and_signatures(self):
        for quote in (
            '在 2026-01-03 15:00:00，"小明"\n<test@example.com> 写道：',
            '小明 <test@example.com>\n于2026年1月3日\n15:00写道：',
            'On Sat, 3 Jan\n2026 at 11:00\nPerson <a@example.com> wrote:',
            '------------------ 原始邮件 ------------------', '寄件人：测试',
            '来自网易邮箱大师', '发自 手机QQ邮箱', '发自网易邮箱大师（手机版）',
            'Sent from NetEase Mail', 'Sent from QQ Mail',
        ):
            with self.subTest(quote=quote):
                self.assertEqual(self.candidate("/status\n\n" + quote + "\n/shutdown")["text"], "/status")
        for tag in ('id="isForwardContent"', 'class="qqmail_quote"', 'id="divNeteaseMailCard"',
                    'class="netease-mailmaster-reply-quote"', 'class="gmail_quote_container"',
                    'class="x_gmail_quote"', 'class="qqmail_signature"'):
            html = f"<p>继续。</p><div {tag}>/shutdown</div>"
            with self.subTest(tag=tag):
                self.assertEqual(self.candidate(html, kind="text/html")["text"], "继续。")
        self.assertEqual(self.candidate("在门口集合\n在 2026年1月3日 小王写道：\n/stop")["text"], "在门口集合")

    def test_parts_select_one_text_body_and_collect_only_attachment_metadata(self):
        msg = envelope(kind="multipart/mixed")
        msg["payload"]["parts"] = [
            {"mime_type": "multipart/alternative", "parts": [
                {"mime_type": "text/html", "body": {"content": "<p>Other text</p>"}},
                {"mime_type": "text/plain", "body": {"content": "This is the reply."}},
            ]},
            {"mime_type": "text/plain", "filename": "data.txt", "part_id": "1",
             "body": {"content": "/shutdown", "size": 9}},
            {"mime_type": "application/pdf", "filename": "plan.pdf", "part_id": "2",
             "body": {"attachment_id": "abcdef", "size": 1000}, "read_attachment_supported": True},
            {"mime_type": "message/rfc822", "filename": "old.eml", "part_id": "3",
             "parts": [{"mime_type": "text/plain", "body": {"content": "/revoke"}}]},
        ]
        item = verify(msg, BOT)
        self.assertEqual(item["text"], "This is the reply.")
        self.assertEqual(len(item["attachments"]), 3)
        self.assertNotIn("shutdown", repr(item))
        self.assertFalse(item["attachments"][0]["read_attachment_supported"])
        self.assertEqual(item["attachments"][1], {
            "filename": "plan.pdf", "part_id": "2", "size_bytes": 1000,
            "attachment_id": "abcdef", "mime_type": "application/pdf", "read_attachment_supported": True,
        })
        self.assertNotIn("/revoke", repr(item))

    def test_attachment_only_message(self):
        msg = envelope(kind="multipart/mixed")
        msg["payload"]["parts"] = [
            {"mime_type": "image/png", "filename": "plan.png",
             "body": {"base64_url_content": "secret", "size": 6}},
        ]
        item = verify(msg, BOT)
        self.assertEqual(item["text"], "")
        self.assertEqual(item["attachments"][0]["filename"], "plan.png")
        self.assertNotIn("secret", repr(item))


class AttachmentRefreshTest(unittest.TestCase):
    def setUp(self):
        self.msg = envelope(kind="multipart/mixed")
        self.part = {"filename": "简介.txt", "mime_type": "text/plain", "part_id": "1",
                     "read_attachment_supported": True, "body": {"attachment_id": "old", "size": 5}}
        self.msg["payload"]["parts"] = [
            {"mime_type": "text/plain", "body": {"content": "修改附件"}},
            self.part,
        ]
        self.admitted = {**verify(self.msg, BOT), "state": "accepted"}
        self.part["body"]["attachment_id"] = "latest"
        self.download = {"message_id": self.msg["id"], "attachment_id": "latest",
                         "filename": "简介.txt", "mime_type": "text/plain; charset=utf-8",
                         "size_bytes": 5, "content_truncated": False}

    def test_refresh_compares_full_envelope_and_fresh_token(self):
        self.assertEqual(attachment(self.msg, BOT, self.admitted, 0),
                         {"message_id": self.msg["id"], "attachment_id": "latest"})
        result = attachment(self.msg, BOT, self.admitted, 0, self.download)
        self.assertTrue(result["metadata_verified"])
        self.assertFalse(result["content_truncated"])
        self.assertEqual(self.admitted["attachments"][0]["attachment_id"], "old")
        self.download.update(content_truncated=True)
        self.assertTrue(attachment(self.msg, BOT, self.admitted, 0, self.download)["content_truncated"])

    def test_reject_stale_mismatched_or_unauthorized_results(self):
        for changed in ({"attachment_id": "old"}, {"message_id": "other"}, {"part_id": "0"}, {"filename": "bad"},
                        {"mime_type": "text/html"}, {"size_bytes": 6}, {"size_bytes": None}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                attachment(self.msg, BOT, self.admitted, 0, {**self.download, **changed})
        for changed in ({"state": "review"}, {"state": "denied"}, {"id": "other"}, {"thread": "other"},
                        {"sender": BOT}, {"time": 1}, {"sent": True}, {"attachments": []}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                attachment(self.msg, BOT, {**self.admitted, **changed}, 0)
        self.msg["payload"]["headers"][-1]["value"] = AUTH.replace("dmarc=pass", "dmarc=fail")
        with self.assertRaises(ValueError):
            attachment(self.msg, BOT, self.admitted, 0)

    def test_require_same_mime_position_type_size_and_name(self):
        for changed in ({"filename": "other"}, {"part_id": "2"}, {"mime_type": "text/html"},
                        {"read_attachment_supported": False}, {"body": {"size": 6}}):
            msg = deepcopy(self.msg)
            msg["payload"]["parts"][1].update(changed)
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                attachment(msg, BOT, self.admitted, 0)
        for index in (True, -1, 1):
            with self.subTest(index=index), self.assertRaises(ValueError):
                attachment(self.msg, BOT, self.admitted, index)

    def test_fallback_name_must_be_unique(self):
        for token in (None, "cut...", "cut…", "cut[truncated]"):
            self.part["body"]["attachment_id"] = token
            self.assertEqual(attachment(self.msg, BOT, self.admitted, 0),
                             {"message_id": self.msg["id"], "filename": "简介.txt"})
        other = deepcopy(self.part)
        other.update(filename="other.txt", part_id="2", body={"attachment_id": "other", "size": 5})
        self.msg["payload"]["parts"].append(other)
        record = {**verify(self.msg, BOT), "state": "accepted"}
        with self.assertRaisesRegex(ValueError, "ambiguous downloaded attachment ID"):
            attachment(self.msg, BOT, record, 0, {**self.download, "attachment_id": "other"})
        other["filename"] = self.part["filename"]
        record = {**verify(self.msg, BOT), "state": "accepted"}
        with self.assertRaisesRegex(ValueError, "ambiguous attachment filename"):
            attachment(self.msg, BOT, record, 0)
        self.part["body"]["attachment_id"] = "other"
        with self.assertRaisesRegex(ValueError, "ambiguous attachment ID"):
            attachment(self.msg, BOT, record, 0)

    def test_cli_validates_download_and_emits_metadata_only(self):
        with TemporaryDirectory() as tmp:
            script = Path(__file__).resolve().parents[1] / "skills/mailpilot/scripts/inbound.py"
            for name, data in (("mail", self.admitted), ("current", self.msg),
                               ("result", {**self.download, "content": [{"text": "secret"}]})):
                (Path(tmp) / name).write_text(json.dumps(data), encoding="utf-8")
            cmd = [sys.executable, "-B", str(script), "attachment", "current", "--mailbox", BOT,
                   "--index", "0", "--admitted", "mail"]
            self.assertEqual(json.loads(subprocess.check_output(cmd, cwd=tmp))["attachment_id"], "latest")
            verified = subprocess.check_output(cmd + ["--download", "result"], cwd=tmp)
            self.assertTrue(json.loads(verified)["metadata_verified"])
            self.assertNotIn(b"secret", verified)


class QuarantineTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.message = envelope(kind="multipart/mixed")
        self.part = {
            "mime_type": "application/octet-stream", "filename": "../../payload.exe",
            "body": {"base64_url_content": base64.urlsafe_b64encode(b"\xff\xfe!").decode(), "size": 3},
        }
        self.message["payload"]["parts"] = [self.part]

    def cached(self):
        entry = save(self.message, BOT, self.root, 0)
        return self.root / entry["path"]

    def test_inline_export_uses_local_names_and_never_overwrites(self):
        path = self.cached()
        self.assertEqual((self.root / ".codex-mail" / ".gitignore").read_bytes(), b"*\n")
        self.assertEqual(path.parent, self.root / ".codex-mail" / "inbox" / self.message["id"])
        self.assertEqual(path.suffix, ".bin")
        self.assertEqual(path.read_bytes(), b"\xff\xfe!")
        self.assertEqual(self.cached(), path)
        path.write_bytes(b"something else")
        with self.assertRaises(ValueError):
            self.cached()
        self.assertEqual(path.read_bytes(), b"something else")

    def test_decoded_text_cache_distinguished_from_original(self):
        self.part.update(mime_type="text/plain", body={"content": "设计"})
        data = save(self.message, BOT, self.root, 0)
        self.assertEqual(data["mode"], "decoded-utf8")
        self.assertEqual((self.root / data["path"]).read_text(encoding="utf-8"), "设计")

    def test_fetch_requires_supported_connector_and_complete_bytes(self):
        self.part["body"] = {"attachment_id": "a1", "size": 3}
        source = self.root / "local"
        source.write_bytes(b"abc")
        with self.assertRaises(ValueError):
            self.cached()
        with self.assertRaises(ValueError):
            save(self.message, BOT, self.root, 0, source)
        self.part["read_attachment_supported"] = True
        entry = save(self.message, BOT, self.root, 0, source)
        self.assertEqual((self.root / entry["path"]).read_bytes(), b"abc")
        source.write_bytes(b"abcd")
        with self.assertRaises(ValueError):
            save(self.message, BOT, self.root, 0, source)

    def test_retention_requires_finished_inactive_id_and_untouched_hash(self):
        first = self.cached()
        self.message["id"] = "second"
        active = self.cached()
        self.message["id"] = "third"
        unrelated = self.cached()
        self.message["id"] = "fourth"
        modified = self.cached()
        modified.write_bytes(b"Keep me.")
        self.message["id"] = "today"
        new = self.cached()
        personal = first.parent / "notes.md"
        personal.write_bytes(b"Personal file")
        old = time.time() - 40 * 86400
        for item in (first, active, unrelated, modified, personal):
            os.utime(item, (old, old))
        self.assertEqual(cleanup(self.root, ["G35-ab", "second", "fourth", "today"], 30, ["second"]),
                         [first.relative_to(self.root).as_posix()])
        self.assertFalse(first.exists())
        for path in (active, unrelated, modified, personal, new):
            self.assertTrue(path.exists())
        for case in ((["../other"], 30), (["x"], 0), ("123", 1)):
            with self.assertRaises(ValueError):
                cleanup(self.root, *case)

    def test_linked_cache_directory_is_not_followed(self):
        other = self.root / "other"
        other.mkdir()
        try:
            link = self.root / ".codex-mail"
            if os.name == "nt":
                # Directory junctions exercise reparse points without developer mode.
                import _winapi
                _winapi.CreateJunction(str(other), str(link))
            else:
                link.symlink_to(other, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaises(ValueError):
            self.cached()
        with self.assertRaises(ValueError):
            cleanup(self.root, [self.message["id"]], 30)
        self.assertFalse(list(other.iterdir()))


if __name__ == "__main__":
    unittest.main()
