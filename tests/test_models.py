"""Host observations are supplied by isolated test fixtures."""
import unittest

import test_pilot as fixtures


BEFORE = {"model": "default", "effort": "ultra"}
TARGET = {"model": "light", "effort": "high"}
CHANGED = {"model": "default", "effort": "medium"}
HOST = {"light": ["low", "high", "ultra"], "default": ["medium", "ultra"]}


class Models(unittest.TestCase):
    def setUp(self):
        self.flow = fixtures.Flow()
        self.addCleanup(self.flow.doCleanups)
        self.flow.setUp()
        self.op = self.flow.runop

    def policy(self, policy, **kwargs):
        self.op("manage", op="revoke", grant=self.flow.g)
        self.flow.g = self.flow.access(fixtures.GUEST, model_policy=policy, **kwargs)

    def select(self, mid="model", **kwargs):
        self.flow.read(mid, text="/model light")
        args = dict(mail=mid, intent="model", choice=TARGET, available=HOST, model_scope="grant")
        return self.op("classify", **{**args, **kwargs})

    def current(self):
        return self.op("model_status", project="星野电台")

    def begin(self, **kwargs):
        return self.op("begin_model", **{**dict(mail="model", actual=BEFORE, available=HOST), **kwargs})

    def apply(self):
        self.begin()
        self.op("confirm_model", mail="model", actual=TARGET)

    def test_disabled_denies_even_with_whitelist(self):
        self.policy("disabled", models=["light"], max_effort="high")
        self.assertEqual(self.select()["state"], "denied")
        self.assertRaises(ValueError, self.op, "review", key="model", allow=True)
        self.assertRaises(ValueError, self.begin)
        self.assertIsNone(self.current())

    def test_review_overrides_whitelist_and_denial_stays_final(self):
        self.policy("review", models=["light"], max_effort="high")
        self.assertEqual(self.select()["state"], "review")
        self.assertRaises(ValueError, self.begin)
        self.op("review", key="model", allow=False)
        self.assertRaises(ValueError, self.op, "confirm_model", mail="model", actual=TARGET)
        self.assertIsNone(self.current())

    def test_whitelist_and_host_catalog(self):
        self.assertRaises(ValueError, self.flow.access, "other@example.org", model_policy="allowlist")
        self.policy("allowlist", models=["light"], max_effort="high")
        self.assertEqual(self.select("higher", choice=dict(TARGET, effort="ultra"))["state"], "review")
        self.assertEqual(self.select("other", choice=BEFORE)["state"], "review")
        self.assertRaises(ValueError, self.select, "bad-list", available={"light": "high"})
        self.assertEqual(self.select()["state"], "accepted")
        self.assertRaises(ValueError, self.begin, available={"light": ["high"]})
        self.assertRaises(ValueError, self.begin, available={"default": ["ultra"]})
        self.assertEqual(self.current()["action"], "apply_model")

    def test_full_never_grants_administration_or_unknown_pairs(self):
        self.policy("full")
        self.flow.read("admin", text="/shutdown")
        self.assertRaises(ValueError, self.op, "classify", mail="admin", intent="manage")
        self.assertRaises(ValueError, self.select, "bad", choice={"model": "x", "effort": "high"})
        self.assertEqual(self.select()["state"], "accepted")
        self.assertRaises(ValueError, self.op, "confirm_model", mail="model", actual=TARGET)
        self.begin()
        self.assertRaises(ValueError, self.begin)
        self.assertRaises(ValueError, self.op, "confirm_model", mail="model", actual=BEFORE)
        self.assertEqual(self.current()["action"], "verify_model")
        self.assertEqual(self.op("confirm_model", mail="model", actual=TARGET)["state"], "applied")

    def test_task_holds_other_work_through_delivery_and_restore(self):
        t = self.flow.work()
        other = self.flow.work("other")
        self.assertRaises(ValueError, self.select, "no-task", model_scope="task")
        self.assertRaises(ValueError, self.select, "bad-scope", task=t)
        self.select(model_scope="task", task=t)
        self.op("review", key="model", allow=True)
        self.assertIn(["apply_model", "model"], self.flow.tick()["actions"])
        self.assertRaises(ValueError, self.flow.step, t, "start")
        self.apply()
        self.assertIn(["hold", other], self.flow.tick()["actions"])
        self.assertRaises(ValueError, self.flow.step, other, "start")
        self.flow.step(t, "start")
        self.flow.step(t, "finish")
        self.assertIsNone(self.current()["action"])
        self.flow.send(self.flow.draft("delivery", task=t), "out")
        self.flow.step(t, "complete")
        self.assertIn(["restore_model", "model"], self.flow.tick()["actions"])
        self.assertRaises(ValueError, self.flow.step, other, "start")
        self.op("begin_restore", mail="model", actual=TARGET, available=HOST)
        self.assertIn(["verify_restore", "model"], self.flow.tick()["actions"])
        self.assertRaises(ValueError, self.op, "confirm_restore", mail="model", actual=TARGET)
        self.assertEqual(self.op("confirm_restore", mail="model", actual=BEFORE)["state"], "restored")
        self.assertIsNone(self.current())
        self.flow.step(other, "start")

    def test_close_model_task_while_waiting_for_approval(self):
        t = self.flow.work()
        self.select(model_scope="task", task=t)
        self.flow.step(t, "cancel")
        self.assertRaises(ValueError, self.op, "review", key="model", allow=True)
        self.assertIsNone(self.current())

    def test_shutdown_in_flight_with_unchanged_settings(self):
        self.policy("full")
        self.select()
        self.begin()
        result = self.op("manage", op="shutdown", project="星野电台")
        self.assertEqual(result["model"]["action"], "restore_model")
        self.assertIsNone(self.flow.tick()["next_minutes"])
        self.assertRaises(ValueError, self.op, "confirm_model", mail="model", actual=TARGET)
        self.op("confirm_restore", mail="model", actual=BEFORE)
        self.assertIsNone(self.current())

    def test_expiry_does_not_overwrite_other_desktop_choice(self):
        self.policy("full", end=self.flow.now+60)
        self.select()
        self.apply()
        self.flow.now += 61
        result = self.flow.tick()
        self.assertEqual(result["model"]["previous"], BEFORE)
        self.assertIsNone(result["next_minutes"])
        self.assertRaises(ValueError, self.op, "begin_restore", mail="model", actual=CHANGED,
                          available=HOST)
        self.assertRaises(ValueError, self.op, "begin_restore", mail="model", actual=TARGET,
                          available={"light": ["high"]})
        self.assertRaises(ValueError, self.op, "confirm_restore", mail="model", actual=CHANGED)
        result = self.op("confirm_restore", mail="model", actual=CHANGED, keep_current=True)
        self.assertEqual(result["state"], "kept")
        self.assertIsNone(self.current())

    def test_busy_worker_and_duplicate_model_selection(self):
        self.policy("full")
        t = self.flow.work()
        self.flow.step(t, "start")
        self.select()
        self.assertRaises(ValueError, self.begin)
        self.flow.step(t, "pause")
        self.apply()
        self.assertRaises(ValueError, self.select, "another")
        self.assertEqual(self.current()["previous"], BEFORE)
        self.assertEqual(self.op("manage", op="revoke", grant=self.flow.g)["model"]["action"],
                         "restore_model")

    def test_same_scope_changes_preserve_first_observation(self):
        self.policy("full")
        self.select()
        self.apply()
        t = self.flow.work()
        self.assertRaises(ValueError, self.select, "different", task=t, choice=CHANGED, model_scope="task")
        self.select("second", choice=CHANGED)
        self.assertRaises(ValueError, self.op, "begin_model", mail="second", actual=BEFORE,
                          available=HOST)
        self.op("begin_model", mail="second", actual=TARGET, available=HOST)
        self.op("confirm_model", mail="second", actual=CHANGED)
        self.assertEqual(self.current()["previous"], BEFORE)
        self.op("manage", project="星野电台", op="shutdown")
        self.assertRaises(ValueError, self.op, "begin_restore", mail="second", actual=TARGET,
                          available=HOST)
        self.op("begin_restore", mail="second", actual=CHANGED, available=HOST)
        self.op("confirm_restore", mail="second", actual=BEFORE)
        self.assertIsNone(self.current())

    def test_revoked_before_second_change_keeps_restoration_target(self):
        self.policy("full")
        self.select()
        self.apply()
        self.select("second", choice=CHANGED)
        stopped = self.op("manage", op="revoke", grant=self.flow.g)
        self.assertEqual(stopped["model"]["previous"], BEFORE)
        self.assertRaises(ValueError, self.op, "begin_restore", mail="second", actual=CHANGED,
                          available=HOST)
        self.op("begin_restore", mail="second", actual=TARGET, available=HOST)
        self.op("confirm_restore", mail="second", actual=BEFORE)

    def test_task_scope_drains_until_task_closes(self):
        self.policy("full", end=self.flow.now+60)
        task = self.flow.work()
        self.select(model_scope="task", task=task)
        self.apply()
        self.flow.now += 61
        self.assertIn(["run", task], self.flow.tick()["actions"])
        self.flow.step(task, "start")
        self.flow.step(task, "cancel")
        self.assertEqual(self.current()["action"], "restore_model")
        self.assertIsNone(self.flow.tick()["next_minutes"])

    def test_expired_waiting_task_releases_model_when_monitoring_stops(self):
        self.policy("full", end=self.flow.now+60)
        task = self.flow.work()
        self.select(model_scope="task", task=task)
        self.apply()
        self.flow.step(task, "start")
        self.flow.step(task, "wait", question="Which paper size?")
        self.flow.now += 61
        plan = self.flow.tick()
        self.assertIsNone(plan["next_minutes"])
        self.assertIn(["owner_needed", task], plan["actions"])
        self.assertIn(["restore_model", "model"], plan["actions"])

    def test_restart_checks_observation_before_another_dispatch(self):
        self.policy("full")
        self.select()
        self.begin()
        other = fixtures.Pilot(self.flow.folder / "state", lambda: self.flow.now)
        self.addCleanup(other.con.close)
        action = fixtures.mailpilot.execute
        status = action(other, "tick", dict(project="星野电台", resume=True))
        self.assertIn(["verify_model", "model"], status["actions"])
        self.assertRaises(ValueError, action, other, "begin_model",
                          dict(mail="model", actual=BEFORE, available=HOST))
        action(other, "confirm_model", dict(mail="model", actual=TARGET))
        self.assertEqual(self.current()["state"], "applied")

    def test_uncertain_send_blocks_dispatch(self):
        self.policy("full")
        self.select()
        out = self.flow.draft(mail="model")
        self.op("claim", out=out)
        self.assertRaises(ValueError, self.begin)
        self.op("receipt", out=out, gmail_id="msg", thread="conversation")
        self.apply()

    def test_expired_unstarted_request_never_reactivates(self):
        self.policy("full", end=self.flow.now+60)
        self.select()
        self.flow.now += 61
        self.op("manage", op="extend", grant=self.flow.g, end=self.flow.now+120)
        self.assertRaises(ValueError, self.begin)
        self.assertIsNone(self.current())

    def test_quota_and_grant_scope(self):
        self.policy("full", settings={"quota": {"10080": 20}})
        second = "other@example.org"
        self.flow.access(second)
        self.flow.read("second", who=second, thread="separate")
        other = self.op("classify", mail="second", intent="revise")["task"]
        self.select()
        self.assertRaises(ValueError, self.begin)
        self.assertRaises(ValueError, self.begin, limits={"10080": {"usedPercent": 80}})
        self.begin(limits={"10080": {"usedPercent": 50}})
        self.op("confirm_model", mail="model", actual=TARGET)
        self.assertRaises(ValueError, self.flow.step, other, "start")


if __name__ == "__main__":
    unittest.main()
