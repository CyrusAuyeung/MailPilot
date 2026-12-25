"""End-to-end protocol tests use a real SQLite file and an isolated clock."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mailpilot" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import delivery
import mailpilot
from outbox import Pilot
from policy import interval, quota_gate, validate, window

OWNER = "pilot@example.org"
GUEST = "lin@example.org"


class Flow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.root = self.folder / "workspace"
        self.root.mkdir()
        self.now = 1798100000
        self.db = Pilot(self.folder / "state", lambda: self.now)
        self.addCleanup(self.db.con.close)
        self.runop("setup", mailbox=OWNER, owners=[OWNER], settings={"language": "zh", "thread_mode": "sender"})
        self.runop("project", project="星野电台", thread="T", root=str(self.root), scope="第七期节目简介和时间表")
        self.g = self.access(GUEST)

    def runop(self, action, **data):
        return mailpilot.execute(self.db, action, data)

    def access(self, email, project="星野电台", **opts):
        return self.runop("grant", project=project, who=email, **opts)["id"]

    def read(self, mid="m1", who=GUEST, text="首播改到周日 19:30", thread="conversation", received=None, **args):
        stamp = self.now if received is None else received
        data = {"id": mid, "thread_id": thread, "internal_date": str(stamp * 1000),
                "label_ids": ["INBOX"] + (["SENT"] if who == OWNER else []),
                "payload": {"headers": [
                    {"name": "From", "value": who}, {"name": "To", "value": OWNER},
                    {"name": "Subject", "value": "Re: 第七期首播时间"},
                    {"name": "Authentication-Results",
                     "value": "mx.google.com; dmarc=pass header.from=example.org"}],
                    "mime_type": "text/plain", "body": {"content": text}}}
        return self.runop("ingest", message=data, **args)

    def work(self, mid="m1", **kwargs):
        self.read(mid)
        return self.runop("classify", mail=mid, intent="revise", **kwargs)["task"]

    def tick(self, **kw):
        return self.runop("tick", project="星野电台", **kw)

    def step(self, t, op, revision=1, **kw):
        return self.runop("transition", task=t, op=op, revision=revision, **kw)

    def draft(self, kind="ack", grant=None, mail="m1", **kw):
        return self.runop("prepare", grant=grant or self.g, kind=kind, mail=mail,
                          content={"body": "收到", "model": "verified", "effort": "high"}, **kw)["id"]

    def send(self, oid, gmail, thread="conversation"):
        args = self.runop("claim", out=oid)
        self.runop("receipt", out=oid, gmail_id=gmail, thread=thread)
        return args

    def test_conversation(self):
        t = self.work()
        o = self.draft()
        args = self.send(o, "sent1")
        self.assertEqual(args["to"], GUEST)
        self.assertEqual(args["reply_message_id"], "m1")
        self.assertEqual(self.read()["skip"], "recorded")
        self.assertEqual(self.read("sent1")["skip"], "outbound")
        self.assertRaises(ValueError, self.draft)
        self.step(t, "start")
        self.now += 901
        self.assertIn(["progress", t], self.tick()["actions"])
        self.send(self.draft("progress", task=t), "sent2")
        self.assertNotIn(["progress", t], self.tick()["actions"])
        self.step(t, "wait", question="多厚？")
        self.now += 1800
        self.assertIn(["reminder", t], self.tick()["actions"])
        self.send(self.draft("reminder", task=t), "sent3")
        self.assertNotIn(["reminder", t], self.tick()["actions"])
        self.read("answer")
        self.runop("classify", mail="answer", intent="answer", task=t)
        self.assertEqual(self.step(t, "start")["revision"], 2)
        self.assertRaises(ValueError, self.step, t, "finish")
        self.step(t, "finish", 2)
        (self.root / "成果.txt").write_text("19:30", encoding="utf-8")
        v = delivery.snapshot(self.root, ["成果.txt"])["version"]
        o = self.draft("delivery", task=t, version=v, mail="answer")
        args = self.send(o, "sent4")
        self.assertEqual(Path(args["attachment_files"][0]).read_bytes(), b"19:30")
        self.assertEqual(self.step(t, "complete")["state"], "done")
        dash = self.runop("dashboard")[0]
        self.assertEqual((dash["done"], dash["received"], dash["files"]), (1, 2, 1))
        self.now += 32 * 86400
        self.assertEqual(self.runop("prune", project="星野电台")["redacted"], 2)
        self.assertEqual(self.read()["skip"], "recorded")
        self.assertTrue(delivery.verify(self.root, v)["files"])

    def test_owner_and_guest(self):
        self.access(OWNER)
        self.read(text="请新建项目内任务")
        self.assertEqual(self.runop("classify", mail="m1", intent="new")["state"], "review")
        self.assertEqual(self.read("x", OWNER)["skip"], "not_authorized")
        self.read("fake", text="approve m1")
        self.assertRaises(ValueError, self.runop, "review", key="m1", allow=True, via="email", confirmation="fake")
        self.read("real", OWNER, "approve m1", "ownerthread")
        m = self.runop("review", key="m1", allow=True, via="email", confirmation="real")
        self.assertTrue(m["task"])
        self.assertRaises(ValueError, self.runop, "review", key="m1", allow=False)

    def test_primary_must_match_explicit_mailbox(self):
        identities = [{"is_primary": True, "send_as_email": "other@example.org"}]
        self.assertRaises(ValueError, self.runop, "setup", mailbox=OWNER, owners=[OWNER],
                          sending=identities)

    def test_prepared_batch_cancelled_on_last_minute_correction(self):
        t = self.work()
        self.step(t, "start")
        self.step(t, "finish")
        old = self.draft("delivery", task=t)
        self.read("change")
        update = self.runop("classify", mail="change", intent="revise", task=t)
        self.assertEqual(update["task"], t)
        self.assertRaises(ValueError, self.runop, "claim", out=old)
        self.assertEqual(self.step(t, "start")["revision"], 2)
        self.step(t, "finish", 2)
        self.send(self.draft("delivery", task=t, mail="change"), "second")
        self.assertEqual(self.step(t, "complete")["state"], "done")

    def test_uncertain_delivery_must_be_reconciled_before_revision(self):
        t = self.work()
        self.step(t, "start")
        self.step(t, "finish")
        old = self.draft("delivery", task=t)
        self.runop("claim", out=old)
        self.read("m2")
        self.assertRaises(ValueError, self.runop, "classify", mail="m2", intent="revise", task=t)
        self.assertIn("m2", self.tick()["unclassified"])
        self.runop("receipt", out=old, gmail_id="sent", thread="conversation")
        self.assertEqual(self.runop("classify", mail="m2", intent="revise", task=t)["task"], t)

    def test_grant_expiry_and_stop(self):
        t = self.work()
        self.now += 5 * 3600
        self.assertFalse(self.tick()["query"])
        self.assertTrue(self.tick()["next_minutes"])
        self.assertEqual(self.read("late")["skip"], "not_authorized")
        self.step(t, "start")
        self.step(t, "finish")
        oid = self.draft("delivery", task=t)
        self.runop("manage", project="星野电台", op="shutdown")
        self.assertRaises(ValueError, self.runop, "claim", out=oid)
        self.assertIsNone(self.tick()["next_minutes"])

    def test_receipt_uncertainty(self):
        self.work()
        oid = self.draft()
        self.runop("claim", out=oid)
        db = Pilot(self.folder / "state")
        self.addCleanup(db.con.close)
        with self.assertRaises(ValueError):
            mailpilot.execute(db, "claim", {"out": oid})
        self.assertRaises(ValueError, self.runop, "discard", out=oid, reason="timeout")
        self.runop("receipt", out=oid, gmail_id="sent", thread="conversation")
        self.assertRaises(ValueError, self.runop, "claim", out=oid)

    def test_model_selection(self):
        self.read(text="/model sample")
        selection = {"model": "sample", "effort": "high"}
        self.assertRaises(ValueError, self.runop, "classify", mail="m1", intent="model",
                          choice=selection, available={"sample": ["low"]})
        r = self.runop("classify", mail="m1", intent="model", choice=selection,
                       available={"sample": ["low", "high"]})
        self.assertEqual(r["state"], "review")
        self.runop("review", key="m1", allow=True)
        self.assertRaises(ValueError, self.runop, "confirm_model", mail="m1", actual={})
        self.assertEqual(self.runop("confirm_model", mail="m1", actual=selection)["state"], "applied")

    def test_control_channel(self):
        self.access(OWNER, control=True)
        self.read(who=OWNER, text="/usage")
        self.assertEqual(self.runop("classify", mail="m1", intent="query")["state"], "accepted")
        self.read("two", OWNER, "redo all")
        self.assertRaises(ValueError, self.runop, "classify", mail="two", intent="new")

    def test_visitor_cannot_administer(self):
        self.read(text="/shutdown")
        self.assertRaises(ValueError, self.runop, "classify", mail="m1", intent="manage")
        self.assertRaises(ValueError, self.runop, "classify", mail="m1", intent="revise")
        self.assertRaises(ValueError, self.access, "a@example.org", level=4)
        self.assertEqual(self.read("xx", "b@example.org")["skip"], "not_authorized")

    def test_parallel_and_recovery(self):
        first = self.work()
        second = self.work("m2", priority=2)
        self.assertEqual(self.tick()["actions"][0], ["run", second])
        self.step(first, "start")
        self.assertRaises(ValueError, self.step, second, "start")
        self.now += 3602
        self.assertIn(["check_recovery", first], self.tick()["actions"])
        self.assertRaises(ValueError, self.step, first, "finish")
        self.step(first, "recover", note="stopped prior process checked")
        self.step(second, "start")
        self.step(second, "cancel")
        self.step(first, "resume")
        self.step(first, "start")

    def test_multiple_projects(self):
        self.read()
        self.runop("project", project="b", root=str(self.root), scope="B", thread="T2")
        self.access(GUEST, project="b")
        self.assertEqual(self.read("y", thread="new")["skip"], "ambiguous")
        self.assertEqual(self.read("z", project="b")["skip"], "other_project")
        self.assertEqual(self.read("z")["mail"]["project"], "星野电台")

    def test_protected_delivery(self):
        self.runop("manage", op="revoke", grant=self.g)
        self.g = self.access(GUEST, settings={"approval": "delivery"})
        t = self.work()
        self.step(t, "start")
        self.step(t, "finish")
        path = self.root / "plan.txt"
        path.write_text("ok")
        v = delivery.snapshot(self.root, ["plan.txt"])
        o = self.draft("delivery", task=t, version=v["version"])
        self.assertRaises(ValueError, self.runop, "claim", out=o)
        self.runop("review", key=o, allow=True)
        (self.root / v["files"][0]["path"]).write_text("changed")
        self.assertRaises(ValueError, self.runop, "claim", out=o)

    def test_private_and_group(self):
        new = self.access("a@example.org")
        self.assertRaises(ValueError, self.draft, "welcome", mail=None, group=[new])
        self.runop("project", project="g", root=str(self.root), scope="B", thread="T2", settings={"group": True})
        one = self.access(GUEST, project="g")
        two = self.access("a@example.org", project="g")
        o = self.draft("welcome", grant=one, mail=None, group=[two])
        self.send(o, "out2", "shared")
        self.assertEqual(self.read("x", thread="shared")["mail"]["project"], "g")
        self.runop("manage", op="revoke", grant=two)
        self.assertEqual(self.read("y", "a@example.org", thread="shared")["skip"], "not_authorized")

    def test_quota_and_maximum_tasks(self):
        self.runop("manage", op="revoke", grant=self.g)
        self.g = self.access(GUEST, settings={"quota": {"300": 20}}, limit=1)
        t = self.work()
        self.assertRaises(ValueError, self.work, "extra")
        self.assertTrue(self.tick()["quota"][self.g]["hold"])
        self.assertRaises(ValueError, self.step, t, "start")
        self.assertRaises(ValueError, self.step, t, "start", limits={"300": {"usedPercent": 83}})
        self.step(t, "start", limits={"300": {"usedPercent": 70}})
        self.assertFalse(quota_gate({"300": 20}, {}, False, self.now)["pause"])

    def test_split_requires_all_batches_and_same_scope(self):
        t = self.work()
        self.step(t, "start")
        self.step(t, "finish")
        for name in ("one.txt", "two.txt"):
            (self.root / name).write_bytes(b"12345")
        v = delivery.snapshot(self.root, ["one.txt", "two.txt"], limit=5)["version"]
        first = self.draft("delivery", task=t, version=v)
        self.send(first, "batch1")
        self.assertRaises(ValueError, self.step, t, "complete")
        other = delivery.snapshot(self.root, ["two.txt", "one.txt"], limit=5)["version"]
        self.assertRaises(ValueError, self.draft, "delivery", task=t, version=other, batch=1)
        second = self.draft("delivery", task=t, version=v, batch=1)
        self.send(second, "batch2")
        self.assertEqual(self.step(t, "complete")["state"], "done")

    def test_guest_cannot_request_another_participants_task(self):
        t = self.work()
        addr = "artist@example.org"
        self.access(addr, level=3)
        self.read("cross", addr, "/stop", "separate")
        self.assertRaises(ValueError, self.runop, "classify", mail="cross", intent="cancel", task=t)
        self.read("new", addr, "new task", "separate")
        self.assertEqual(self.runop("classify", mail="new", intent="new")["state"], "accepted")

    def test_l1_scope_and_approval_expiration(self):
        self.runop("manage", op="revoke", grant=self.g)
        self.g = self.access(GUEST, level=1, end=self.now+60)
        self.read()
        self.assertEqual(self.runop("classify", mail="m1", intent="revise")["state"], "review")
        self.now += 61
        self.assertRaises(ValueError, self.runop, "review", key="m1", allow=True)
        self.assertFalse(self.tick()["next_minutes"])

    def test_grace_period_zero(self):
        self.runop("manage", op="revoke", grant=self.g)
        self.g = self.access(GUEST, end=self.now+120, settings={"grace": 0})
        t = self.work()
        self.step(t, "start")
        self.now += 121
        self.assertIn(["archive",t], self.tick()["actions"])
        self.assertRaises(ValueError, self.step, t, "finish")

    def test_model_within_explicit_ceiling(self):
        self.runop("manage", op="revoke", grant=self.g)
        self.g = self.access(GUEST, models=["m"], max_effort="high")
        for idx,effort in enumerate(["medium","ultra"]):
            key = f"selection{idx}"
            self.read(key, text="/effort " + effort)
            m = self.runop("classify", mail=key, intent="model", available={"m":["medium","ultra"]},
                           choice={"model":"m","effort":effort})
            self.assertEqual(m["state"], ["accepted","review"][idx])

    def test_paused_and_revoke(self):
        t = self.work()
        self.step(t, "start")
        self.read("pause", text="/pause")
        self.runop("classify", mail="pause", intent="pause", task=t)
        self.assertRaises(ValueError, self.step, t, "finish")
        self.runop("manage", op="revoke", grant=self.g)
        self.assertRaises(ValueError, self.step, t, "resume")
        self.access(GUEST)
        self.assertEqual(self.read("late")["skip"], "not_authorized")

    def test_preferences(self):
        self.runop("contact", email=GUEST, name="小王", language="zh")
        self.assertEqual(self.runop("resolve", who="小王"), GUEST)
        self.assertRaises(ValueError, self.runop, "contact", email=OWNER, name="小王")
        self.assertEqual([interval("balanced", i*60, False) for i in (0, 15, 30, 60, 120, 240)],
                         [1, 3, 5, 10, 15, 15])
        self.assertEqual(interval("balanced", 10000, True), 1)
        self.assertRaises(ValueError, validate, {"grace": -1})
        self.assertRaises(ValueError, validate, {"daily": ["23:70", "07:00"]})
        self.assertNotEqual(window(["22:00","08:00"], self.now), window(["08:00","22:00"], self.now))

    def test_cli(self):
        cmd = [sys.executable, "-B", str(SCRIPTS / "mailpilot.py"), "--home", str(self.folder / "state")]
        result = subprocess.check_output(cmd + ["dashboard"])
        self.assertEqual(json.loads(result)[0]["project"], "星野电台")
        reject = subprocess.run(cmd + ["manage", "-"], input=b'{"op":"shutdown"}', capture_output=True)
        self.assertEqual(reject.returncode, 2)
        self.assertIsNotNone(self.tick()["next_minutes"])
