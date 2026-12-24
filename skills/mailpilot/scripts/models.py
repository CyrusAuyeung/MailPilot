"""Thread-local model reservations and host readbacks. No host settings are changed here."""
from functools import wraps

from ledger import Ledger
from policy import EFFORTS, availability, model_request, require, safe


def _observed(pair):
    require(isinstance(pair, dict) and set(pair) == {"model", "effort"}
            and safe(pair["model"], "model") == pair["model"] and pair["effort"] in EFFORTS,
            "read the actual thread model and effort")


class ModelSelection(Ledger):
    """The project has one Codex thread. Reserve it before asking the host to change it."""

    def _model_task_open(self, mail):
        if not mail.get("task"):
            return True
        task = self.get("task", mail["task"])
        return task["state"] in ("queued", "running", "paused", "waiting")

    def _reserve_model(self, mail):
        require(self._model_task_open(mail), "model target already closed")
        current = self._sync_model(mail["project"])
        if current:
            require(current["state"] == "applied" and current["grant"] == mail["grant"]
                    and current["task"] == mail.get("task") and current["choice"] != mail["choice"],
                    "resolve the previous model request first")
            # Several changes in one scope share the original restoration target.
            mail.update(previous_model=current["previous"], replaces_model=current["choice"],
                        replaces_mail=current["mail"], model_scope=current["scope"])
        self.put("model", dict(id=mail["project"], project=mail["project"], mail=mail["id"]))

    def model_status(self, project):
        """Read-only, owner-facing state. Use only freshly observed host values for mail."""
        p = self.get("project", project)
        slot = self.get("model", project, True)
        if not slot:
            return None
        m = self.get("mail", slot["mail"])
        state = m["state"]
        if m.get("restore_unavailable") or state not in (
                "accepted", "applying", "applied", "restore_pending", "restoring"):
            return None
        g = self.get("grant", m["grant"])
        status = availability(g, self.now)
        closed = p["stopped"] or status in ("revoked", "expired")
        if m.get("task"):
            # A selected task includes its delivery. Accepted work may drain after expiry.
            t = self.get("task", m["task"])
            if state == "applied":
                closed = p["stopped"] or availability(g, self.now, True) in ("expired", "revoked")
                if status == "expired" and (g.get("quota_hold") or t["state"] in ("waiting", "paused")):
                    closed = True
            closed |= t["state"] in ("done", "cancelled", "expired")
            if state == "accepted" and t["state"] == "delivering":
                closed = True
        if closed and state != "restoring":
            state = "restore_pending" if m.get("previous_model") else "cancelled"
        if state == "accepted" and status == "active" and not g.get("quota_hold"):
            action = "apply_model"
        else:
            action = {"applying": "verify_model", "restore_pending": "restore_model",
                      "restoring": "verify_restore"}.get(state)
        return dict(mail=m["id"], grant=m["grant"], thread=p["thread"], task=m.get("task"),
                    scope=m.get("model_scope", "grant"), state=state, action=action,
                    choice=m["choice"], previous=m.get("previous_model"),
                    replaces=m.get("replaces_model") if "applied" not in m else None)

    def _sync_model(self, project):
        info = self.model_status(project)
        if info and info["state"] in ("cancelled", "restore_pending"):
            m = self.get("mail", info["mail"])
            if info["state"] != m["state"]:
                m.update(state=info["state"])
                self.put("mail", m)
                self.event(project, "model_" + m["state"], m["id"])
            if info["state"] == "cancelled":
                return None
        return info

    def _current_model(self, mail, states):
        m = self.get("mail", mail)
        status = self.model_status(m["project"])
        require(status and status["mail"] == mail and status["state"] in states,
                "no matching model operation")
        return m

    def _idle(self, project):
        require(not any(t["state"] == "running" for t in self.rows("task", project)),
                "checkpoint and pause running work before changing the thread model")
        require(not any(o["state"] == "sending" for o in self.rows("out", project)),
                "reconcile pending sends before changing the thread model")

    def begin_model(self, mail, actual, available, limits=None):
        """Freeze the observed original before dispatch. Recheck both host choices."""
        m = self._current_model(mail, ("accepted",))
        g = self.get("grant", m["grant"])
        require(availability(g, self.now) == "active" and self._model_task_open(m),
                "inactive model request")
        require(not g["quota_hold"] and not self.gate(g, limits)["pause"], "quota blocked")
        self._idle(m["project"])
        model_request(g, m["choice"], available)
        model_request({"level": 4}, actual, available)
        if m.get("replaces_model"):
            require(m["replaces_model"] == actual, "host model changed before the next selection")
            model_request({"level": 4}, m["previous_model"], available)
        m.setdefault("previous_model", actual)
        m.update(state="applying", requested_at=self.now)
        self.event(m["project"], "begin_model", mail)
        return self.put("mail", m)

    def confirm_model(self, mail, actual):
        """Read back the exact model and effort after the host changes this thread."""
        m = self.get("mail", mail)
        require(m.get("intent") == "model" and m.get("choice") == actual,
                "model or effort not yet verified")
        g = self.get("grant", m["grant"])
        require(availability(g, self.now) == "active", "inactive model request")
        if m["state"] == "accepted" and "model_scope" not in m:
            # Pre-1.3 direct confirmations had no pre-change observation to restore.
            info = self.model_status(m["project"])
            require(not info or info["mail"] == mail, "another model request is active")
            require(not g["cfg"]["quota"] and not g["quota_hold"],
                    "begin_model with fresh quota data required")
            self._idle(m["project"])
            m.update(restore_unavailable=True)
        else:
            self._current_model(mail, ("applying",))
        m.update(state="applied", applied=self.now)
        self.event(m["project"], "confirm_model", mail)
        return self.put("mail", m)

    def begin_restore(self, mail, actual, available):
        """Compare before restoring. Never overwrite an unexpected host selection."""
        m = self._current_model(mail, ("restore_pending",))
        self._idle(m["project"])
        require(actual != m["previous_model"], "already restored, use confirm_restore")
        expected = [m["choice"]] if "requested_at" in m else []
        if "replaces_model" in m and "applied" not in m:
            expected.append(m["replaces_model"])
        require(actual in expected, "host model changed, reconcile before restoring")
        model_request({"level": 4}, m["previous_model"], available)
        m.update(state="restoring", restore_started=self.now)
        self.event(m["project"], "begin_restore", mail)
        return self.put("mail", m)

    def confirm_restore(self, mail, actual, keep_current=False):
        """Resolve a readback or the desktop owner's explicit decision to keep a change."""
        _observed(actual)
        require(type(keep_current) is bool, "explicit desktop decision required")
        m = self._current_model(mail, ("accepted", "applying", "applied",
                                       "restore_pending", "restoring"))
        restored = m.get("previous_model") == actual
        require(restored or keep_current, "previous model or effort not yet verified")
        m.update(state="restored" if restored else "kept", resolved=self.now, final_model=actual)
        self.event(m["project"], "model_" + m["state"], mail)
        return self.put("mail", m)

    @staticmethod
    def _model_allows(info, task):
        return (not info or info["state"] == "applied" and
                (info["task"] == task["id"] if info["task"] else info["grant"] == task["grant"]))

    @wraps(Ledger.tick)
    def tick(self, project, limits=None, **kwargs):
        result = super().tick(project, limits=limits, **kwargs)
        info = self._sync_model(project)
        if info:
            result["model"] = info
            if info["action"]:
                result["actions"].insert(0, [info["action"], info["mail"]])
            for action in result["actions"]:
                if action[0] == "run" and not self._model_allows(info, self.get("task", action[1])):
                    action[0] = "hold"
        return result

    @wraps(Ledger.manage)
    def manage(self, op, grant=None, project=None, end=None, **kwargs):
        if op in ("revoke", "extend"):
            project = self.get("grant", grant)["project"]
        if op == "extend":
            self._sync_model(project)
        result = super().manage(op, grant=grant, project=project, end=end, **kwargs)
        info = self._sync_model(project)
        if info:
            result["model"] = info
        return result
