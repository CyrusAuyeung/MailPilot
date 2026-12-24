"""Personal mail routes using synthetic Gmail messages and a temporary ledger."""
import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "mailpilot" / "scripts"))
import mailpilot
from outbox import Pilot

PRIMARY = "pilot@example.org"
ALIAS = "alternate@example.org"
EXTERNAL = "owner@example.net"
PROJECT = "个人测试"


class PersonalMail(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.now = 1798100000
        self.db = Pilot(self.root / "state", lambda: self.now)
        self.addCleanup(self.db.con.close)

    def op(self, action, **args):
        return mailpilot.execute(self.db, action, args)

    def begin(self, owner=EXTERNAL):
        return self.op("begin_verify", mailbox=PRIMARY, email=owner, profile_email=ALIAS,
                       sending=[{"is_primary": True, "send_as_email": PRIMARY}], language="zh")["send"]

    def proof(self, owner=EXTERNAL, masked=False):
        args = self.begin(owner)
        code = re.search(r"\b[A-F0-9]{12}\b", args["payload"]["body"]["content"])[0]
        sent = {"id": "proof", "thread_id": "proof", "internal_date": str(self.now * 1000),
                "label_ids": ["SENT"], "payload": {**args["payload"], "headers": [
                    {"name": "From", "value": PRIMARY}, {"name": "To", "value": owner},
                    {"name": "Subject", "value": args["subject"]}]}}
        receipt = {"id": sent["id"], "thread_id": sent["thread_id"]}
        if masked:
            content = sent["payload"]["body"]["content"]
            sent["payload"]["body"]["content"] = content.replace(code, "[one-time authentication code withheld]")
            self.assertRaises(ValueError, self.op, "verify_sent", email=owner, message=sent)
            self.assertRaises(ValueError, self.op, "verify_sent", email=owner, message=sent,
                              receipt={**receipt, "id": "other"})
        self.sent = sent
        self.op("verify_sent", email=owner, message=sent, receipt=receipt)
        return {"id": "answer1", "thread_id": "proof", "internal_date": str(self.now * 1000),
                "label_ids": ["INBOX"], "payload": {"mime_type": "text/plain",
                    "body": {"content": code + "\r\n\r\n> quoted text"},
                    "headers": [{"name": "From", "value": owner}, {"name": "To", "value": PRIMARY},
                                {"name": "Authentication-Results",
                                 "value": "mx.google.com; dmarc=pass header.from=" + owner.split("@")[1]}]}}

    def start(self, owner):
        if owner != PRIMARY:
            self.op("check_verify", email=owner, message=self.proof(owner))
            self.op("confirm_verify", email=owner, mailbox=PRIMARY, confirmed=True)
        self.op("setup", mailbox=PRIMARY, owners=[owner],
                sending=[{"is_primary": True, "send_as_email": PRIMARY}])
        self.op("project", project=PROJECT, thread="desktop", root=str(self.root), scope="测试")
        self.grant = self.op("grant", project=PROJECT, who=owner)["id"]
        self.assertEqual(self.send("welcome", "welcome")["to"], owner)

    def send(self, kind, mid, mail=None):
        out = self.op("prepare", grant=self.grant, kind=kind, mail=mail,
                      content={"body": "测试"})["id"]
        args = self.op("claim", out=out)
        self.op("receipt", out=out, gmail_id=mid, thread="welcome")
        self.now += 1
        return args

    def read(self, mid="manual", sender=EXTERNAL, to=PRIMARY, sent=False, dmarc="pass"):
        headers = [("From", sender), ("To", to), ("Subject", "Re: 个人测试")]
        if sent:
            labels = ["SENT"]
        else:
            labels = ["INBOX"]
            headers.append(("Reply-To", "other@example.net"))
            if dmarc:
                headers.append(("Authentication-Results",
                                f"mx.google.com; dmarc={dmarc} header.from={sender.split('@')[1]}"))
        message = {
            "id": mid, "thread_id": "welcome", "internal_date": str(self.now * 1000),
            "label_ids": labels, "payload": {
                "headers": [{"name": key, "value": value} for key, value in headers],
                "mime_type": "text/plain", "body": {"content": "/status"},
            },
        }
        return self.op("ingest", message=message, project=PROJECT)

    def rejected(self, **kwargs):
        try:
            result = self.read(**kwargs)
        except ValueError:
            return
        self.assertIn("skip", result)
        self.assertNotIn("mail", result)

    def test_independent_owner_and_reply_to_authorized_address(self):
        self.start(EXTERNAL)
        result = self.read()
        self.assertEqual(result["authorization"]["level"], 4)
        self.assertEqual(result["mail"]["sender"], EXTERNAL)
        self.assertEqual(self.read()["skip"], "recorded")
        self.op("classify", mail="manual", intent="query")
        args = self.send("reply", "answer", mail="manual")
        self.assertEqual((args["to"], args["reply_message_id"]), (EXTERNAL, "manual"))
        self.assertEqual(self.read("answer", PRIMARY, EXTERNAL, sent=True)["skip"], "outbound")

    def test_external_owner_requires_gmail_dmarc_pass(self):
        self.start(EXTERNAL)
        for result in (None, "fail"):
            with self.subTest(dmarc=result):
                self.rejected(dmarc=result)
        self.assertFalse(self.op("history", project=PROJECT)["mail"])

    def test_thread_does_not_authorize_another_sender(self):
        self.start(EXTERNAL)
        self.rejected(sender="other@example.net")
        self.rejected(to="other@example.net")
        self.rejected(to=PRIMARY + ", other@example.net")
        self.assertFalse(self.op("history", project=PROJECT)["mail"])

    def test_sent_copy_to_alias_is_not_an_external_owner_command(self):
        self.start(EXTERNAL)
        self.rejected(sender=PRIMARY, to=ALIAS, sent=True)
        self.assertFalse(self.op("history", project=PROJECT)["mail"])

    def test_only_independent_addresses_and_one_verification_send(self):
        for email in (PRIMARY, ALIAS):
            self.assertRaises(ValueError, self.begin, email)
        self.begin()
        self.assertRaises(ValueError, self.begin)

    def test_verification_is_not_a_grant(self):
        reply = self.proof()
        self.assertRaises(ValueError, self.op, "setup", mailbox=PRIMARY, owners=[EXTERNAL])
        self.op("check_verify", email=EXTERNAL, message=reply)
        self.assertRaises(ValueError, self.op, "check_verify", email=EXTERNAL, message=reply)
        self.assertRaises(ValueError, self.op, "confirm_verify", email=EXTERNAL,
                          mailbox=PRIMARY, confirmed=False)
        self.assertRaises(ValueError, self.op, "setup", mailbox=PRIMARY, owners=[EXTERNAL])
        self.op("confirm_verify", email=EXTERNAL, mailbox=PRIMARY, confirmed=True)
        self.assertRaises(ValueError, self.op, "setup", mailbox=ALIAS, owners=[EXTERNAL])
        self.op("setup", mailbox=PRIMARY, owners=[EXTERNAL])
        self.assertEqual(self.op("ingest", message=reply), {"skip": "verification_only"})
        self.assertFalse(self.op("dashboard"))

    def test_masked_sent_copy_needs_matching_receipt_and_original_reply_code(self):
        reply = self.proof(masked=True)
        masked = {**reply, "payload": {**reply["payload"],
                  "body": {"content": "[one-time authentication code withheld]"}}}
        self.assertRaises(ValueError, self.op, "check_verify", email=EXTERNAL, message=masked)
        result = self.op("check_verify", email=EXTERNAL, message=reply)
        self.assertEqual(result["state"], "awaiting_desktop")

    def test_pending_send_blocks_self_mail_until_reconciled(self):
        self.start(PRIMARY)
        out = self.op("prepare", grant=self.grant, kind="status", event="check", content={"body": "OK"})
        self.op("claim", out=out["id"])
        self.rejected(sender=PRIMARY, sent=True)
        self.op("receipt", out=out["id"], gmail_id="status", thread="welcome")
        self.assertIn("mail", self.read(sender=PRIMARY, sent=True))

    def test_direct_reply_is_a_distinct_desktop_decision(self):
        reply = self.proof(masked=True)
        parent = "<unique-letter@example.org>"
        self.sent["payload"]["headers"].append({"name": "Message-ID", "value": parent})
        payload = reply["payload"]
        payload["body"]["content"] = "[one-time authentication code withheld]"
        payload["headers"].extend([{"name": key, "value": parent}
                                   for key in ("In-Reply-To", "References")])
        check = dict(email=EXTERNAL, message=reply, sent=self.sent)
        self.assertRaises(ValueError, self.op, "check_verify", **check)
        payload["headers"][2]["value"] += "; dkim=pass; spf=pass"
        for key in (-1, -2):
            payload["headers"][key]["value"] = "<unrelated@example.org>"
            self.assertRaises(ValueError, self.op, "check_verify", **check)
            payload["headers"][key]["value"] = parent
        self.assertRaises(ValueError, self.op, "check_verify", **{**check, "sent": {**self.sent, "id": "other"}})
        payload["body"]["content"] = "wrong-code"
        self.assertRaises(ValueError, self.op, "check_verify", **check)
        payload["body"]["content"] = "[one-time authentication code withheld]"
        result = self.op("check_verify", **check)
        self.assertEqual(result["method"], "direct_reply")
        confirm = dict(email=EXTERNAL, mailbox=PRIMARY, confirmed=True)
        self.assertRaises(ValueError, self.op, "confirm_verify", **confirm)
        self.assertRaises(ValueError, self.op, "setup", mailbox=PRIMARY, owners=[EXTERNAL])
        self.op("confirm_verify", **confirm, method="direct_reply")
        self.op("setup", mailbox=PRIMARY, owners=[EXTERNAL])

    def test_verification_checks_original_thread_new_text_authentication_and_deadline(self):
        reply = self.proof()
        payload = reply["payload"]
        for extra in ({"thread_id": "other"}, {"label_ids": ["SENT"]},
                      {"payload": {**payload, "body": {"content": "ok\n> " + payload["body"]["content"]}}},
                      {"payload": {**payload, "headers": payload["headers"][:2]}},
                      {"payload": {**payload, "headers": payload["headers"] +
                                   [{"name": "Cc", "value": "other@example.net"}]}}):
            self.assertRaises(ValueError, self.op, "check_verify", email=EXTERNAL, message={**reply, **extra})
        self.now += 1800
        self.assertRaises(ValueError, self.op, "check_verify", email=EXTERNAL, message=reply)

    def test_primary_self_mail_still_requires_sent_label(self):
        self.start(PRIMARY)
        plan = self.op("tick", project=PROJECT)
        self.assertEqual(plan["threads"], ["welcome"])
        self.assertEqual(plan["query"], [])
        self.rejected(sender=PRIMARY)
        result = self.read(sender=PRIMARY, sent=True)
        self.assertEqual(result["mail"]["grant"], self.grant)
        self.assertEqual(result["authorization"]["level"], 4)
