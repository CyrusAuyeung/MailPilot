"""Work authorization and task state machine. Desktop approval is a separate action."""
from ledger import uid
from models import ModelSelection
from policy import ACTIVE, LEVELS, availability, model_request, require, safe


class Work(ModelSelection):
    def classify(self, mail, intent, task=None, title=None, priority=0, review=False,
                 choice=None, available=None, resource=None, model_scope=None):
        m = self.get("mail", mail)
        require(m["state"] == "new", "message already classified")
        g = self.get("grant", m["grant"])
        require(availability(g, self.now) == "active", "outside grant window")
        if intent in ("deny", "ignore"):
            m.update(intent=intent, state="denied" if intent == "deny" else "ignored")
            return self.put("mail", m)
        shortcut = m["shortcut"]
        if shortcut:
            name = shortcut["name"]
            target = ({"pause": "pause", "resume": "resume", "stop": "cancel"}.get(name)
                      or ("manage" if name in ("invite", "revoke", "extend", "shutdown") else
                          "model" if name in ("model", "effort") and shortcut["args"] else "query"))
            require(intent == target, f"shortcut requires {target}")
            require(g["level"] >= shortcut["required"] or shortcut["required"] < 4,
                    "owner-only shortcut")
        require(intent in LEVELS and (not g["control"] or intent in ("manage", "query", "model")),
                "intent not allowed on channel")
        require(intent != "manage" or g["level"] == 4, "owner-only operation")
        if task:
            t = self.get("task", task)
            require(t["project"] == m["project"], "different project")
            same = t["grant"] == g["id"] or g["level"] == 4
            require(same or (g["cfg"]["group"] and intent in ("answer", "feedback", "revise", "query")
                             and g["id"] in self.get("binding", m["thread"])["grants"]
                             and t["grant"] in self.get("binding", m["thread"])["grants"]),
                    "wrong task participant")
            if intent in ("pause", "resume", "cancel"):
                require(same, "control your own tasks only")
        if intent in ("pause", "resume", "cancel"):
            require(task, "target task required")
        if intent == "model":
            if g.get("model_policy") == "disabled":
                m.update(intent=intent, state="denied", reason="model_disabled")
                return self.put("mail", m)
            if model_scope is not None or task:
                scope = model_scope if model_scope is not None else "task"
                require(scope == ("task" if task else "grant"), "task scope requires one task ID")
                m["model_scope"] = scope
            if task:
                require(t["state"] in ("queued", "running", "waiting", "paused"),
                        "choose an open model target")
            review = not model_request(g, choice or {}, available or {}) or review
        else:
            require(not choice and model_scope is None, "use model intent")
        require(type(priority) is int and 0 <= priority <= 2, "priority must be 0, 1 or 2")
        if intent in ("new", "scope"):
            require(not task, "a new task cannot replace an existing one")
        work = intent in ("new", "revise", "scope")
        requires_review = (review or LEVELS[intent] > g["level"] or intent == "scope"
                           or (g["level"] < 4 and work and g["cfg"]["approval"] == "each"))
        m.update(intent=intent, task=task, title=safe(title or m["subject"] or intent),
                 priority=priority, choice=choice, resource=safe(resource or "project"))
        if requires_review:
            m["state"] = "review"
            return self.put("mail", m)
        return self.accept(m)

    def review(self, key, allow, via="desktop", confirmation=None):
        """Only the first confirmed decision for an exact record can win."""
        require(type(allow) is bool, "explicit decision required")
        target = "out" if key.startswith("O-") else "mail"
        obj = self.get(target, key)
        require(obj["state"] == "review", "no pending decision")
        if via == "email":
            reply = self.get("mail", confirmation)
            owner = self.get("grant", reply["grant"])
            expected = ("approve " if allow else "deny ") + key
            require(reply["state"] == "new" and owner["level"] == 4
                    and availability(owner, self.now) == "active" and reply["time"] >= obj.get("created", obj.get("time"))
                    and reply["project"] == obj["project"] and reply["text"].strip() == expected,
                    "one fresh, explicit owner decision required")
            reply.update(state="decided", decision=key)
            self.put("mail", reply)
        else:
            require(via == "desktop", "unknown approval channel")
        self.event(obj["project"], "approve" if allow else "deny", key)
        if allow and target == "mail":
            return self.accept(obj)
        obj["state"] = "approved" if allow else "denied"
        return self.put(target, obj)

    def accept(self, m):
        g = self.get("grant", m["grant"])
        require(availability(g, self.now) == "active", "inactive authorization")
        action, key = m["intent"], m["task"]
        if action == "model":
            self._reserve_model(m)
        m.update(state="accepted", accepted=self.now)
        if action in ("pause", "resume", "cancel"):
            self.transition(key, action)
        if action in ("answer", "feedback", "revise", "scope", "new"):
            t = self.get("task", key) if key else None
            if t and t["state"] == "delivering" and action in ("revise", "answer"):
                drafts = [o for o in self.rows("out", t["project"])
                          if o["task"] == t["id"] and o["kind"] == "delivery"]
                require(not any(o["state"] == "sending" for o in drafts),
                        "reconcile in-flight batch in Sent before processing this correction")
                for old in drafts:
                    if old["state"] in ("ready", "review", "approved"):
                        old.update(state="cancelled", reason="superseded")
                        self.put("out", old)
                t.update(state="queued")
            if t and t["state"] in ("done", "cancelled", "expired", "delivering"):
                require(action == "revise" or action in ("answer", "feedback"), "closed task")
                t = None
            if not t and action in ("new", "revise", "scope"):
                require(g["limit"] is None or g["count"] < g["limit"], "task limit reached")
                g["count"] += 1
                self.put("grant", g)
                t = dict(id=uid("MP"), project=m["project"], grant=g["id"], state="queued",
                         title=m["title"], resource=m["resource"], created=self.now, priority=0,
                         previous=key, messages=[], revision=0)
            if t:
                t["messages"].append(m["id"])
                t["revision"] += 1
                t.update(updated=self.now, priority=max(m["priority"], t["priority"]))
                if t["state"] == "waiting" and action != "feedback":
                    t.update(state="queued", remind=None)
                self.put("task", t)
                m["task"] = t["id"]
            else:
                m["task"] = None
        self.event(m["project"], "accepted", m["id"])
        return self.put("mail", m)

    def transition(self, task, op, limits=None, revision=None, question=None, note=None):
        t = self.get("task", task)
        p = self.get("project", t["project"])
        g = self.get("grant", t["grant"])
        cfg, state = g["cfg"], t["state"]
        require(state in ACTIVE and not p["stopped"] and not g["disabled"], "inactive task")
        if op in ("start", "check", "finish", "wait", "resume", "progress"):
            require(availability(g, self.now, True) == "active", "outside working window")
            require(not self.gate(g, limits)["pause"], "quota blocked")
            if g["quota_hold"]:
                require(availability(g, self.now) == "active" and (cfg["auto_resume"] or op == "resume"),
                        "quota recovery requires active authorization and resume")
                g["quota_hold"] = False
                self.put("grant", g)
        if op in ("check", "finish", "wait", "progress"):
            require(state == "running" and t["lease"] > self.now, "check interrupted worker first")
            require(revision == t["revision"], "read the latest request and corrections before continuing")
        progress = cfg["personal_progress" if g["level"] == 4 else "guest_progress"] * 60
        if op == "start":
            require(state == "queued", "task not queued")
            require(self._model_allows(self._sync_model(t["project"]), t),
                    "resolve thread model before starting this task")
            active = [x for x in self.rows("task") if x["state"] == "running" and
                      self.get("project", x["project"])["root"] == p["root"]]
            require(len(active) < p["cfg"]["parallel"], "parallel limit reached")
            require(all("project" not in (a["resource"], t["resource"])
                        and a["resource"] != t["resource"] for a in active), "resource busy")
            t.update(state="running", started=self.now, due=self.now + progress, lease=self.now + 3600)
        elif op in ("progress", "check"):
            t["lease"] = self.now + 3600
            if op == "progress":
                t.update(last_progress=self.now, due=self.now + progress)
        elif op == "wait":
            t.update(state="waiting", question=safe(question, "question"),
                     remind=self.now + cfg["reminder"] * 60 if cfg["reminder"] else None)
        elif op == "reminded":
            require(state == "waiting" and t["remind"] and self.now >= t["remind"], "not due")
            t["remind"] = None
        elif op == "cancel":
            t["state"] = "cancelled"
        elif op == "pause":
            require(state in ("queued", "waiting", "running"), "cannot pause")
            t["state"] = "paused"
        elif op == "resume":
            require(state == "paused", "not paused")
            t["state"] = "queued"
        elif op == "recover":
            require(state == "running" and t["lease"] <= self.now and note,
                    "verify process status and side effects before recovering")
            t["state"] = "paused"
        elif op == "finish":
            t["state"] = "delivering"
        elif op == "complete":
            receipts = [o for o in self.rows("out", t["project"])
                        if o["task"] == task and o["kind"] == "delivery" and o["revision"] == t["revision"]
                        and o["state"] not in ("cancelled", "denied")]
            require(state == "delivering" and receipts and all(o["state"] == "sent" for o in receipts)
                    and len({o["version"] for o in receipts}) == 1
                    and {o["batch"] for o in receipts} == set(range(receipts[0]["total"])),
                    "confirm all delivery receipts first")
            t["state"] = "done"
        else:
            raise ValueError("unsupported transition")
        if note:
            t["note"] = note
        t["updated"] = self.now
        self.event(t["project"], op, task)
        self.put("task", t)
        if op in ("complete", "cancel", "finish"):
            self._sync_model(t["project"])
        return t
