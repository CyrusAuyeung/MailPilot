"""Recipient-facing output uses public labels, never the private ledger."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/mailpilot/scripts"))
import delivery
import mailpilot


class RecipientMail(unittest.TestCase):
    def render(self, kind, **extra):
        result = delivery.render({"project": "Workshop", "kind": kind, **extra})
        self.assertIn("width=device-width", result["html"])
        self.assertIn("overflow-wrap:anywhere", result["html"])
        for part in (result["text"], result["html"]):
            self.assertEqual(part.count(delivery.STAMP), 1)
        return result

    def test_welcome_roles_and_language(self):
        for level, zh, en in [(1, "补充资料", "reference files"),
                              (2, "修改或导出", "edits or exports"),
                              (3, "调整优先级", "set priorities"),
                              (4, "直接描述任务", "Describe the task")]:
            for lang, words in [("zh-CN", zh), ("en-GB", en)]:
                with self.subTest(level=level, lang=lang):
                    result = self.render("welcome", lang=lang, level=level, end=1798121290,
                                         rules="private-rule", grant="G-owner", quota={"private": 1})
                    for part in (result["text"], result["html"]):
                        self.assertIn(words, part)
                        self.assertIn("/status", part)
                        self.assertIn("/permissions" if level < 4 else "/models", part)
                        self.assertRegex(part, r"UTC[+-]\d{2}:\d{2}")
                        for private in (f"L{level}", "G-owner", "private", "/usage", "/shutdown"):
                            self.assertNotIn(private, part)

    def test_control_and_review_guides(self):
        text = self.render("welcome", level=4, control=True)["text"]
        self.assertIn("approval email", text)
        self.assertNotIn("Describe the task", text)
        for approval, words in [("each", "approve each task"), ("delivery", "reviews replies")]:
            result = self.render("welcome", level=2, approval=approval)
            self.assertIn(words, result["text"])
        with self.assertRaises(ValueError):
            self.render("welcome", level=2, control=True)

    def test_custom_welcome_is_explicit(self):
        result = self.render("welcome", level=2, guide=False, end=1798121290,
                             subject="Invitation", title="Your invitation", body="See below.",
                             sections=[{"heading": "Project access", "lines": ["Tell me your edits."]}],
                             hint="Reply by Friday.")
        self.assertEqual(result["subject"], "Invitation")
        for part in (result["html"], result["text"]):
            for expected in ("Your invitation", "See below.", "Tell me your edits.", "Reply by Friday."):
                self.assertIn(expected, part)
            self.assertNotIn("/status", part)
            self.assertNotIn("UTC", part)

    def test_delivery_and_resend_preserve_public_identifiers(self):
        name = "Plan-" + "a" * 145 + ".pdf"
        for kind in ["delivery", "reply"]:
            result = self.render(kind, lang="zh", subject="Re: Review", task="MP-203",
                                 model="example", effort="high", version="v3", total=3, batch=1,
                                 files=[dict(name=name, size=59, path="private/file", sha256="private-hash")])
            self.assertEqual(result["subject"], "Re: Review")
            for part in (result["text"], result["html"]):
                for expected in ("版本 v3", "邮件 2/3", "MP-203", "example", "high", name, "59 B", "/files"):
                    self.assertIn(expected, part)
                self.assertNotIn("private", part)
                if kind == "reply":
                    self.assertIn("重发文件", part)
        for invalid in [dict(version="20261224T142930Z-abfa288b1e07"), dict(version="../file"),
                        dict(version="v1", batch=1, total=1)]:
            with self.assertRaises(ValueError):
                self.render("delivery", **invalid)

    def test_expiry_respects_grace_control_and_explicit_body(self):
        for grace, words in [(None, "将继续处理"), (0, "此时停止"), (5, "5 分钟")]:
            result = self.render("status", lang="zh", expiry=True, body="", end=1798121290, grace=grace)
            for part in (result["text"], result["html"]):
                self.assertIn("即将到期", part)
                self.assertIn("UTC", part)
                self.assertIn(words, part)
                self.assertNotIn("继续交流", part)
        text = self.render("status", expiry=True, end=1798121290, control=True, level=4)["text"]
        self.assertIn("Approval access", text)
        self.assertNotIn("Accepted work", text)
        custom = self.render("status", expiry=True, end=1798121290, body="Custom cutoff.", hint="")
        self.assertIn("Custom cutoff.", custom["text"])
        self.assertNotIn("UTC", custom["text"])
        with self.assertRaises(ValueError):
            self.render("status", expiry=True, end=None)

    def test_owner_counts_are_private_and_do_not_include_unrelated_ledger_fields(self):
        counts = {"received": 12, "done": 5, "files": 6, "approvals": 0, "quota": "private"}
        result = self.render("summary", level=4, body="", counts=counts)
        self.assertIn("Messages received  12", result["text"])
        self.assertIn("Tasks completed  5", result["text"])
        self.assertIn("Attachments sent  6", result["text"])
        self.assertIn("Awaiting approval  0", result["text"])
        self.assertNotIn("Reply to this email", result["text"])
        self.assertNotIn("private", result["html"])
        zh = self.render("summary", level=4, lang="zh", body="", counts=counts)
        self.assertIn("等待审批  0", zh["text"])
        for level in (None, 1, 2, 3):
            with self.assertRaises(ValueError):
                self.render("summary", level=level, counts=counts)
        with self.assertRaises(ValueError):
            self.render("summary", level=4, counts={"files": -1})

    def test_translated_copy_has_no_automatic_english_or_chinese_lines(self):
        labels = dict(welcome="招待", model="モデル", effort="推論", unknown="未確認",
                      hint="返信してください", delivery="納品", status="状況")
        for kind in ("welcome", "delivery", "status"):
            result = self.render(kind, lang="ja", labels=labels, level=2, end=1798121290,
                                 body="詳しくは本文をご覧ください。", version="v1",
                                 expiry=kind == "status")
            self.assertIn("未確認", result["text"])
            self.assertNotIn("/status", result["text"])
            self.assertNotIn("Version", result["text"])
            self.assertNotIn("Access ends", result["text"])
        with self.assertRaises(ValueError):
            self.render("status", lang="ja", labels=labels, end=1798121290, expiry=True)


class OutboxMail(unittest.TestCase):
    """All transport events are simulated inside a temporary project."""

    owner = "owner@example.org"
    guest = "guest@example.org"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "samples"
        self.root.mkdir()
        self.now = 1798100000
        self.db = mailpilot.Pilot(Path(temp.name) / "state", lambda: self.now)
        self.addCleanup(self.db.con.close)
        self.op("setup", mailbox=self.owner, owners=[self.owner], settings={"language": "zh"})
        self.op("project", project="Wing", thread="desktop", root=str(self.root),
                scope="private scope", settings={"thread_mode": "invitation"})
        self.control = self.op("grant", project="Wing", who=self.owner, control=True)["id"]

    def op(self, action, **data):
        return mailpilot.execute(self.db, action, data)

    def sent(self, out, mid):
        args = self.op("claim", out=out["id"])
        self.assertEqual(args["to"], self.guest)
        self.assertEqual(args["payload"]["parts"][0]["body"]["content"], out["body"]["text"])
        self.assertEqual(args["payload"]["parts"][1]["body"]["content"], out["body"]["html"])
        self.op("receipt", out=out["id"], gmail_id=mid, thread="guest-thread")

    def invite(self, **options):
        self.grant = self.op("grant", project="Wing", who=self.guest, level=2,
                             end=self.now + 1800, rules="private rule", **options)["id"]
        welcome = self.op("prepare", grant=self.grant, kind="welcome", content={})
        self.sent(welcome, "invitation")
        return welcome["body"]["text"]

    def request(self, mid, body, intent, task=None):
        fields = {"From": self.guest, "To": self.owner, "Subject": "Re: Wing",
                  "Authentication-Results": "mx.google.com; dmarc=pass header.from=example.org"}
        msg = dict(id=mid, thread_id="guest-thread", label_ids=["INBOX"], internal_date=str(self.now * 1000),
                   payload=dict(mime_type="text/plain", body={"content": body},
                                headers=[dict(name=k, value=v) for k, v in fields.items()]))
        self.op("ingest", message=msg, project="Wing")
        return self.op("classify", mail=mid, intent=intent, task=task)["task"]

    def deliver(self, mid, previous=None):
        task = self.request(mid, "修改节目简介", "revise", previous)
        self.op("transition", task=task, op="start")
        (self.root / "episode.txt").write_text(mid, encoding="utf-8")
        snapshot = delivery.snapshot(self.root, ["episode.txt"])
        self.op("transition", task=task, op="finish", revision=1)
        out = self.op("prepare", grant=self.grant, kind="delivery", mail=mid, task=task,
                      version=snapshot["version"], content=dict(model="demo", effort="high"))
        self.sent(out, "delivery-" + mid)
        self.op("transition", task=task, op="complete")
        return out

    def test_prior_versions_are_labeled_for_the_recipient(self):
        welcome = self.invite(language="en")
        self.assertIn("edits or exports", welcome)
        self.assertNotIn("private", welcome)
        first = self.deliver("first")
        second = self.deliver("second", first["task"])
        self.request("again", "/resend v1", "query")
        resend = self.op("prepare", grant=self.grant, kind="reply", mail="again",
                         version=first["version"], content=dict(model="demo", effort="high"))
        for record, original, version in ((first, first, "v1"), (second, second, "v2"), (resend, first, "v1")):
            self.assertEqual(record["body"]["subject"], "Re: Wing")
            for fmt in ("text", "html"):
                message = record["body"][fmt]
                self.assertIn(original["task"], message)
                self.assertIn("Version " + version, message)
                self.assertIn("demo", message)
                self.assertIn("high", message)
                self.assertNotIn(original["version"], message)
                self.assertNotIn("private", message)
        self.assertEqual(resend["files"], first["files"])
        self.assertNotEqual(resend["files"], second["files"])
        self.sent(resend, "resend-first")

    def test_two_changes_based_on_v1_get_different_versions(self):
        self.invite()
        first = self.deliver("first")
        self.deliver("second", first["task"])
        self.deliver("third", first["task"])
        sent = self.op("versions", grant=self.grant)
        self.assertEqual(sorted(row["label"] for row in sent), ["v1", "v2", "v3"])
        self.assertEqual(self.op("versions", grant=self.control), [])

    def test_public_expiry_and_private_summary_use_distinct_languages(self):
        self.invite(language="en")
        control = self.op("prepare", grant=self.control, kind="welcome", content={})
        self.op("claim", out=control["id"])
        self.op("receipt", out=control["id"], gmail_id="owner-invite", thread="owner-thread")
        self.deliver("first")
        with self.assertRaises(ValueError):
            self.op("notice", grant=self.grant, kind="expiry")
        self.now += 1200
        notice = self.op("notice", grant=self.grant, kind="expiry", mail="first")
        self.assertIn("Access ends soon", notice["body"]["text"])
        self.assertIn("UTC", notice["body"]["text"])
        self.assertNotIn(self.control, notice["body"]["html"])
        self.sent(notice, "expiry")
        with self.assertRaises(ValueError):
            self.op("notice", grant=self.grant, kind="expiry")
        self.now += 601
        with self.assertRaisesRegex(ValueError, "private owner"):
            self.op("notice", grant=self.grant, kind="summary")
        summary = self.op("notice", grant=self.control, kind="summary")
        self.assertEqual(summary["to"], [self.owner])
        self.assertIn("完成任务  1", summary["body"]["text"])
        self.assertIn("已发附件  1", summary["body"]["text"])
        self.assertNotIn(self.guest, summary["body"]["html"])
        self.assertNotIn("New requests", summary["body"]["html"])
        args = self.op("claim", out=summary["id"])
        self.assertEqual(args["reply_message_id"], "owner-invite")
        self.assertEqual(args["to"], self.owner)
        self.op("receipt", out=summary["id"], gmail_id="summary", thread="owner-thread")
        self.assertNotIn(["summary", self.control], self.op("tick", project="Wing")["actions"])
        self.op("manage", op="extend", grant=self.grant, end=self.now + 300)
        self.now += 301
        self.assertIn(["summary", self.control], self.op("tick", project="Wing")["actions"])

    def test_language_falls_back_to_new_text_before_project_default(self):
        self.assertIn("如何参与", self.invite())
        self.request("question", "Which files are available?", "query")
        response = self.op("prepare", grant=self.grant, kind="reply", mail="question",
                           content={"body": "No files yet."})
        self.assertIn("Reply to this email", response["body"]["text"])
        self.assertNotIn("继续交流", response["body"]["html"])


if __name__ == "__main__":
    unittest.main()
