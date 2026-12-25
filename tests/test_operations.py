"""Desktop operations with synthetic Gmail data, a temporary database and a controlled clock."""
from datetime import datetime
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_pilot as fixtures
from outbox import Pilot
from policy import interval


def usage(weekly=52, short=None, plan="pro"):
    row = dict(planType=plan, primary=dict(windowDurationMins=10080, usedPercent=weekly))
    if short is not None:
        row["secondary"] = dict(windowDurationMins=300, usedPercent=short)
    return {"rateLimitsByLimitId": {"codex": row}}


class Operations(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.Flow()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.op = self.f.runop
        self.project = "星野电台"

    def replace_grant(self, **opts):
        self.op("manage", op="revoke", grant=self.f.g)
        self.f.g = self.f.access(fixtures.GUEST, **opts)
        return self.f.g

    def test_profile_and_alias_confirmation(self):
        data = dict(profile_email="profile@example.org",
                    sending=[dict(is_primary=True, send_as_email=fixtures.OWNER),
                             dict(verification_status="accepted", send_as_email="alias@example.org")])
        result = self.op("identity", **data)
        self.assertTrue(result["needs_confirmation"])
        self.assertEqual(result["aliases"], ["alias@example.org"])
        self.assertRaises(ValueError, self.op, "begin_verify", mailbox=fixtures.OWNER,
                          email=result["aliases"][0], **data)
        params = dict(mailbox=fixtures.OWNER, owners=[fixtures.OWNER], **data)
        self.assertRaises(ValueError, self.op, "setup", **params)
        self.assertEqual(self.op("setup", confirmed=True, **params)["sender"], fixtures.OWNER)
        self.assertRaises(ValueError, self.op, "identity", sending=[data["sending"][0]]*2)

    def test_invitation_only_after_receipt(self):
        g = self.replace_grant(settings={"thread_mode": "invitation"})
        self.assertFalse(self.f.tick()["query"])
        self.assertFalse(self.f.tick()["threads"])
        self.assertEqual(self.f.read()["skip"], "not_authorized")
        oid = self.f.draft("welcome", mail=None)
        self.assertEqual(self.f.read()["skip"], "not_authorized")
        self.f.send(oid, "welcome-copy")
        self.assertEqual(self.f.tick()["threads"], ["conversation"])
        self.assertEqual(self.f.read(thread="unrelated")["skip"], "not_authorized")
        self.assertEqual(self.f.read()["mail"]["grant"], g)
        self.assertEqual(self.f.read()["skip"], "recorded")
        self.op("manage", op="revoke", grant=g)
        self.assertFalse(self.f.tick()["threads"])

    def test_renewal_gap_and_old_invitation_are_ineligible(self):
        start = self.f.now
        g = self.replace_grant(settings={"thread_mode":"invitation"}, end=start+180)
        self.f.now += 90
        self.f.send(self.f.draft("welcome",mail=None),"welcome-copy")
        self.f.now = start + 300
        self.op("manage",op="extend",grant=g,end=start+600)
        for stamp in (start+10, start+250):
            self.assertEqual(self.f.read(received=stamp)["skip"], "not_authorized")
        self.assertEqual(self.f.read(received=start+300)["mail"]["grant"], g)

    def pending_messages(self):
        self.f.read("draft")
        self.f.read("request")
        self.assertEqual(self.op("classify", mail="request", intent="new")["state"], "review")

    def test_expiry_keeps_accepted_work_and_its_delivery_review(self):
        self.replace_grant(end=self.f.now + 60, settings={"approval": "delivery"})
        task = self.f.work()
        self.f.step(task, "start")
        self.f.step(task, "finish")
        out = self.f.draft("delivery", task=task)
        self.pending_messages()
        self.f.now += 60
        self.assertRaises(ValueError, self.op, "review", key="request", allow=True)
        dashboard = self.op("dashboard")[0]
        self.assertEqual([x["id"] for x in dashboard["pending"]], [out])
        self.assertEqual(dashboard["approvals"], 1)
        plan = self.f.tick()
        self.assertFalse(plan["pending"] or plan["unclassified"])
        for mid in ("draft", "request"):
            self.assertEqual(self.op("show", kind="mail", id=mid)["state"], "expired")
        self.assertEqual(self.op("show", kind="mail", id="m1")["state"], "accepted")
        self.op("review", key=out, allow=True)
        self.f.send(out, "sent")
        self.assertEqual(self.f.step(task, "complete")["state"], "done")

    def test_late_extension_without_a_tick_cannot_revive_old_requests(self):
        grant = self.replace_grant(end=self.f.now + 10)
        self.pending_messages()
        self.f.now += 11
        self.op("manage", op="extend", grant=grant, end=self.f.now + 100)
        self.assertRaises(ValueError, self.op, "classify", mail="draft", intent="revise")
        self.assertRaises(ValueError, self.op, "review", key="request", allow=True)
        self.assertEqual(self.op("dashboard")[0]["open_tasks"], 0)
        self.assertTrue(self.f.work("fresh"))

    def test_prune_expires_unaccepted_mail_without_a_tick(self):
        self.pending_messages()
        self.f.now += 32 * 86400
        self.assertEqual(self.op("prune", project=self.project)["redacted"], 2)
        for mid in ("draft", "request"):
            m = self.op("show", kind="mail", id=mid)
            self.assertEqual((m["state"], m["text"], m["subject"]), ("expired", "", ""))

    def test_off_hours_and_early_renewal_preserve_pending_mail(self):
        now = self.f.now
        daily = [datetime.fromtimestamp(now + seconds).strftime("%H:%M") for seconds in (0, 120)]
        grant = self.replace_grant(end=now + 600, settings={"daily": daily})
        self.pending_messages()
        self.f.now += 300
        self.op("manage", op="extend", grant=grant, end=now + 2 * 86400)
        self.f.now += 600
        plan = self.f.tick()
        self.assertEqual(plan["pending"], ["request"])
        self.assertEqual(plan["unclassified"], ["draft"])
        self.assertRaises(ValueError, self.op, "review", key="request", allow=True)
        self.f.now = now + 86400
        self.assertTrue(self.op("review", key="request", allow=True)["task"])

    def test_invitation_timestamp(self):
        self.replace_grant(settings={"thread_mode":"invitation"})
        start = self.f.now
        self.f.now += 60
        self.f.send(self.f.draft("welcome",mail=None),"welcome-copy")
        self.f.now = start + 90
        self.assertEqual(self.f.read(received=start+15)["skip"], "not_authorized")
        self.assertEqual(self.f.read()["mail"]["grant"], self.f.g)

    def test_short_grant_waits_for_a_verified_thread_before_warning(self):
        g = self.replace_grant(settings={"thread_mode": "invitation"}, end=self.f.now + 300)
        self.assertNotIn(["expiry", g], self.f.tick()["actions"])
        welcome = self.f.draft("welcome", mail=None)
        self.f.send(welcome, "welcome-copy")
        self.assertIn(["expiry", g], self.f.tick()["actions"])
        notice = self.op("notice", grant=g, kind="expiry")
        args = self.f.send(notice["id"], "expiry-mail")
        self.assertEqual(args["reply_message_id"], "welcome-copy")
        self.assertNotIn(["expiry", g], self.f.tick()["actions"])

    def test_old_reminder_cannot_silence_new_deadline(self):
        g = self.replace_grant(end=self.f.now+120)
        o = self.op("notice",grant=g,kind="expiry")
        self.op("claim",out=o["id"])
        self.op("manage",grant=g,op="extend",end=self.f.now+600)
        self.op("receipt",out=o["id"],gmail_id="warning",thread="sent-thread")
        self.assertIn(["expiry",g],self.f.tick()["actions"])

    def test_long_grant_keeps_only_reply_subject_after_pruning(self):
        g = self.replace_grant(settings={"thread_mode": "invitation"}, end=None)
        welcome = self.f.draft("welcome", mail=None)
        sent = self.f.send(welcome, "welcome-copy")
        self.f.now += 31 * 86400
        self.op("prune", project=self.project)
        self.assertNotIn("body", self.op("show", kind="out", id=welcome))
        self.op("manage", op="extend", grant=g, end=self.f.now + 300)
        notice = self.op("notice", grant=g, kind="expiry")
        args = self.f.send(notice["id"], "expiry")
        self.assertEqual((args["reply_message_id"], args["subject"]), ("welcome-copy", sent["subject"]))
        self.f.now += 301
        self.op("prune", project=self.project)
        self.assertNotIn("reply_subject", self.op("show", kind="out", id=welcome))

    def test_resume_hold_before_first_request(self):
        g = self.replace_grant(reserve=30,usage=usage(),settings={"auto_resume":False})
        self.assertFalse(self.f.tick(usage=usage(95))["query"])
        self.assertFalse(self.f.tick(usage=usage(50))["query"])
        self.assertRaises(ValueError,self.op,"resume_quota",grant=g,limits={})
        self.op("resume_quota",grant=g,limits=usage(55))
        self.assertTrue(self.f.tick(usage=usage(55))["query"])

    def test_quota_windows_preserve_protection(self):
        self.assertEqual(self.op("quota_plan", usage=usage(), reserve=30)["quota"], {"10080": 30})
        both = self.op("quota_plan", usage=usage(60,70), reserve=30)
        self.assertTrue(both["pause"])
        self.assertEqual(both["low"], ["300"])
        mixed = self.op("quota_plan", usage=usage(), existing=both["quota"])
        self.assertEqual(mixed["unknown"], ["300"])
        self.assertEqual(mixed["windows"]["10080"]["headroom"], 18)
        self.assertTrue(mixed["pause"])
        self.assertRaises(ValueError, self.op, "quota_plan", usage={})
        self.assertRaises(ValueError, self.op, "quota_plan", usage=usage(), reserve=True)
        missing = self.op("quota_plan", usage=usage(20), required=[300])
        self.assertEqual(missing["unknown"], ["300"])

    def test_account_data_selection_and_stale_data(self):
        raw = usage(60)
        raw["rateLimits"] = {"primary": {"windowDurationMins":300,"usedPercent":99}}
        scoped = raw["rateLimitsByLimitId"]["codex"]
        scoped["secondary"] = dict(windowDurationMins=10080, usedPercent=83)
        self.assertEqual(self.op("quota_plan", usage=raw)["low"], ["10080"])
        scoped["secondary"]["resetsAt"] = self.f.now
        self.assertFalse(self.op("quota_plan", usage=raw)["pause"])
        scoped["primary"]["usedPercent"] = None
        self.assertEqual(self.op("quota_plan", usage=raw)["unknown"], ["10080"])

    def test_dynamic_threshold_and_claim(self):
        g = self.replace_grant(reserve=30, usage=usage())
        t = self.f.work()
        o = self.f.draft()
        self.assertRaises(ValueError, self.op, "claim", out=o)
        self.assertRaises(ValueError, self.f.step, t, "start", limits=usage(42, 81))
        blocked = self.f.tick(usage=usage(42,81))
        self.assertFalse(blocked["query"])
        self.assertIn(["hold",g], blocked["changes"])
        self.assertEqual(self.f.tick(usage=usage(42))["quota"][g]["unknown"], ["300"])
        self.assertIn(["resumed",g], self.f.tick(usage=usage(42,11))["changes"])
        self.assertEqual(self.op("claim", out=o, limits=usage(42,11))["to"], fixtures.GUEST)

    def test_cadence_and_check_counts(self):
        for mode, low, high in (("fast",1,3),("balanced",1,15),("economy",5,30),(8,8,8)):
            self.assertEqual(interval(mode, 99999, True),low)
            self.assertEqual(interval(mode, 99999, False),high)
        self.assertEqual(interval("balanced", 99999, False, True),3)
        self.f.now += 7500
        self.assertEqual(self.f.tick(check_id="wake1")["next_minutes"],15)
        self.assertEqual(self.f.tick(check_id="wake1")["checks"],1)
        self.f.read()
        self.assertEqual(self.f.tick()["next_minutes"],1)
        self.assertEqual(self.f.tick(check_id="wake2")["checks"],2)
        self.assertEqual(self.op("dashboard")[0]["checks"],2)

    def test_dashboard_pending_and_quota(self):
        self.replace_grant(reserve=20, usage=usage())
        self.f.read(text="/dashboard")
        self.assertRaises(ValueError,self.op,"classify",mail="m1",intent="query")
        self.op("classify",mail="m1",intent="deny")
        self.f.read("new")
        self.op("classify",mail="new",intent="new",title="补一份预算")
        d = self.op("dashboard",limits=usage(58))[0]
        self.assertEqual([x["id"] for x in d["pending"]],["new"])
        self.assertEqual(d["approvals"],1)
        panel = self.op("dashboard",format="markdown",limits=usage(58))
        for value in ("补一份预算","42%","20%","22 个百分点"):
            self.assertIn(value,panel)
        self.assertNotIn("42%", self.op("dashboard",format="markdown"))
        self.assertEqual(self.f.tick()["checks"],0)
        self.op("manage",op="shutdown",project=self.project)
        self.assertEqual(self.op("dashboard")[0]["approvals"],0)

    def test_restart_and_schedule_cleanup(self):
        self.op("project",project=self.project,thread="T",root=str(self.f.root),scope="第七期节目简介和时间表",automation="A")
        task = self.f.work()
        self.f.step(task,"start")
        self.f.db.con.close()
        self.f.db = Pilot(self.f.folder/"state",lambda:self.f.now)
        self.addCleanup(self.f.db.con.close)
        self.assertIn(["check_worker",task],self.f.tick(resume=True)["recovery"])
        self.assertRaises(ValueError,self.op,"schedule_removed",project=self.project,automation="A",confirmed=True)
        self.f.step(task,"finish")
        self.assertIn(["inspect_delivery",task],self.f.tick()["recovery"])
        self.f.send(self.f.draft("delivery",task=task),"sent1")
        self.assertIn(["complete",task], self.f.tick()["recovery"])
        self.f.step(task,"complete")
        self.f.now += 5*3600
        self.assertEqual(self.f.tick()["schedule"],"delete")
        self.assertRaises(ValueError,self.op,"schedule_removed",project=self.project,automation="wrong",confirmed=True)
        self.op("schedule_removed",project=self.project,automation="A",confirmed=True)
        self.assertEqual(self.f.tick()["schedule"],"none")

    def test_shutdown_keeps_the_old_timer_id_until_removal(self):
        self.op("project", project=self.project, thread="T", root=str(self.f.root),
                scope="第七期节目简介和时间表", automation="old-schedule")
        self.op("manage", op="shutdown", project=self.project)
        self.assertRaisesRegex(ValueError, "previous schedule", self.op, "manage",
                               op="reopen", project=self.project)
        self.assertEqual(self.f.tick()["automation"], "old-schedule")
        self.op("schedule_removed", project=self.project, automation="old-schedule", confirmed=True)
        self.op("manage", op="reopen", project=self.project)
        self.assertFalse(self.f.tick()["query"])

    def test_reconcile_after_timeout(self):
        self.f.work()
        out = self.f.draft()
        args = self.op("claim",out=out)
        self.assertEqual(self.f.tick()["reconcile"],[out])
        parent = dict(id="m1",thread_id="conversation",payload={"headers":[dict(name="Message-ID",value="<m1>")]})
        headers = [dict(name=k,value=v) for k,v in (("From",fixtures.OWNER),("To",fixtures.GUEST),
                   ("Subject",args["subject"]),("In-Reply-To","<m1>"))]
        msg = dict(id="proof",thread_id="conversation",internal_date=str(self.f.now*1000),label_ids=["SENT"],
                   payload={**args["payload"],"headers":headers})
        for index, value in enumerate(("other@example.org","wrong@example.org","wrong","<wrong>")):
            old = headers[index]["value"]
            headers[index]["value"] = value
            self.assertRaises(ValueError,self.op,"reconcile",out=out,message=msg,parent=parent)
            headers[index]["value"] = old
        self.assertRaises(ValueError,self.op,"reconcile",out=out,message={**msg,"thread_id":"wrong"},parent=parent)
        for part in msg["payload"]["parts"]:
            old = part["body"]["content"]
            part["body"]["content"] += "\nunrelated message"
            self.assertRaises(ValueError,self.op,"reconcile",out=out,message=msg,parent=parent)
            part["body"]["content"] = old
        self.assertEqual(self.op("reconcile",out=out,message=msg,parent=parent)["state"],"sent")
        self.assertFalse(self.f.tick()["reconcile"])
        self.assertRaises(ValueError,self.op,"claim",out=out)

    def test_uncertain_delivery_across_zero_grace(self):
        self.replace_grant(end=self.f.now+25,settings={"grace":0})
        task = self.f.work()
        self.f.step(task,"start")
        (self.f.root/"a.txt").write_bytes(b"abc")
        version = fixtures.delivery.snapshot(self.f.root,["a.txt"])["version"]
        self.f.step(task,"finish")
        out = self.f.draft("delivery",task=task,version=version)
        args = self.op("claim",out=out)
        parent = dict(id="m1",thread_id="conversation",payload={"headers":[dict(name="Message-ID",value="<m1>")]})
        headers = [dict(name=k,value=v) for k,v in (("From",fixtures.OWNER),("To",fixtures.GUEST),
                   ("Subject",args["subject"]),("In-Reply-To","<m1>"))]
        part = dict(filename="a.txt",mime_type="text/plain",body=dict(size=3,content="xyz"))
        msg = dict(id="delivered",thread_id="conversation",internal_date=str(self.f.now*1000),
                   label_ids=["SENT"],payload=dict(mime_type="multipart/mixed",
                   parts=[args["payload"],part],headers=headers))
        self.f.now += 40
        self.assertIn(out,self.f.tick(resume=True)["reconcile"])
        self.assertRaises(ValueError,self.op,"reconcile",out=out,message=msg,parent=parent)
        part["body"]["content"] = "abc"
        self.op("reconcile",out=out,message=msg,parent=parent)
        self.assertIn(["complete",task],self.f.tick(resume=True)["recovery"])
        self.assertEqual(self.f.step(task,"complete")["state"],"done")
        self.assertIsNone(self.f.tick()["next_minutes"])

    def test_expired_wait_no_spin(self):
        t = self.f.work()
        self.f.step(t,"start")
        self.f.step(t,"wait",question="时间？")
        self.f.now += 5*3600
        plan = self.f.tick()
        self.assertIsNone(plan["next_minutes"])
        self.assertIn(["owner_needed",t],plan["actions"])
        self.assertEqual(self.op("dashboard")[0]["open_tasks"],1)
