"""Local, transactional storage. No network, provider tokens or project code."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time

from enrollment import Enrollment
from account import Account, identity, observations
from inbound import address, direct_recipient, verify
from policy import (ACTIVE, EFFORTS, availability, command, interval,
                    require, safe, validate, window)
from reporting import Reporting
from storage import state_directory


def uid(prefix):
    return prefix + "-" + secrets.token_hex(6)


def state_home():
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "mailpilot"


class Ledger(Account, Reporting, Enrollment):
    def __init__(self, home=None, clock=time.time):
        self.home = state_directory(state_home() if home is None else home)
        db = self.home / "state.sqlite3"
        self.con = sqlite3.connect(db, timeout=12, isolation_level=None)
        if os.name != "nt":
            db.chmod(0o600)
        self.con.executescript("""
            CREATE TABLE IF NOT EXISTS objects (
              kind TEXT NOT NULL, key TEXT NOT NULL, project TEXT, body TEXT NOT NULL,
              PRIMARY KEY (kind,key));
            CREATE INDEX IF NOT EXISTS scope ON objects(kind,project);
            CREATE TABLE IF NOT EXISTS events (
              seq INTEGER PRIMARY KEY, project TEXT, ts INTEGER, detail TEXT);
            CREATE INDEX IF NOT EXISTS event_lookup ON events(project, detail);
        """)
        self.clock = clock

    @contextmanager
    def transaction(self):
        self.con.execute("BEGIN IMMEDIATE")
        try:
            self.now = int(self.clock())
            yield
            self.con.commit()
        except BaseException:
            self.con.rollback()
            raise

    def get(self, kind, key, optional=False):
        row = self.con.execute("SELECT body FROM objects WHERE kind=? AND key=?", (kind, key)).fetchone()
        if row:
            return json.loads(row[0])
        require(optional, f"unknown {kind}")

    def rows(self, kind, project=None):
        sql = "SELECT body FROM objects WHERE kind=?"
        args = [kind]
        if project is not None:
            sql += " AND project=?"
            args.append(project)
        return [json.loads(r[0]) for r in self.con.execute(sql, args)]

    def put(self, kind, item):
        self.con.execute("INSERT OR REPLACE INTO objects VALUES(?,?,?,?)",
                         (kind, item["id"], item.get("project"), json.dumps(item, ensure_ascii=False)))
        return item

    def event(self, project, action, key):
        self.con.execute("INSERT INTO events(project,ts,detail) VALUES (?,?,?)",
                         (project, self.now, f"{action} {key}"))

    def profile(self):
        return self.get("config", "profile")

    def setup(self, mailbox, owners, settings=None, alias=None, sending=None,
              profile_email=None, confirmed=False):
        """Use only after desktop confirmation and Gmail account/alias verification."""
        mailbox = address(mailbox)
        if sending is not None or profile_email is not None:
            observed = identity(sending, profile_email)
            require(observed["mailbox"] == mailbox, "Gmail primary sender mismatch")
            require(not observed["needs_confirmation"] or confirmed is True,
                    "confirm the Gmail profile and primary address on desktop")
        old = self.check_mailbox(mailbox)
        owners = list(dict.fromkeys(address(x) for x in owners))
        require(owners, "select at least one verified owner address")
        if sending:
            related = set(observed["aliases"]) | {observed["profile_email"]}
            require(not ((set(owners) - {mailbox}) & related), "alias cannot be an independent owner")
        sender = address(alias) if alias else mailbox
        require(sender == mailbox or sender in {address(a["send_as_email"]) for a in sending or []
                if a.get("verification_status") == "accepted"}, "unverified Gmail sender")
        if old and self.rows("project"):
            require((mailbox, owners, sender) == (old["mailbox"], old["owners"], old["sender"]),
                    "use a separate state home for a different identity")
        existing = old["owners"] if old and old["mailbox"] == mailbox else []
        for email in owners:
            if email != mailbox and email not in existing:
                proof = self.get("verified_owner", email, True)
                require(proof and proof["mailbox"] == mailbox,
                        "verify the separate inbox and confirm it on desktop before setup")
        cfg = validate({**(old["cfg"] if old else {}), **(settings or {})})
        return self.put("config", dict(id="profile", mailbox=mailbox, owners=owners,
                                       sender=sender, cfg=cfg))

    def contact(self, email, name, language=None):
        email, name = address(email), safe(name)
        require(not any(c["name"].casefold() == name.casefold() and c["id"] != email
                        for c in self.rows("contact")), "ambiguous nickname")
        return self.put("contact", dict(id=email, name=name,
                                        language=safe(language) if language else None))

    def resolve(self, who):
        matches = [c["id"] for c in self.rows("contact") if c["name"].casefold() == who.casefold()]
        return matches[0] if matches and "@" not in who else address(who)

    def project(self, project, thread, root, scope, settings=None, automation=None):
        safe(project)
        safe(thread)
        safe(scope)
        root = Path(root).expanduser().resolve(strict=True)
        require(root.is_dir() and root.parent != root, "choose a project directory")
        old = self.get("project", project, True)
        require(not any(r["id"] != project and r["thread"] == thread for r in self.rows("project")),
                "thread already bound")
        if old:
            require(old["thread"] == thread and old["root"] == str(root) and old["scope"] == scope,
                    "cannot rebind existing project")
            require(not settings, "reconfigure with new grants")
            if automation:
                old["automation"] = safe(automation)
            return self.put("project", old)
        cfg = validate({**self.profile()["cfg"], **(settings or {})})
        return self.put("project", dict(id=project, thread=thread, root=str(root), scope=scope,
                                        cfg=cfg, last=self.now, automation=automation,
                                        stopped=False, created=self.now))

    def grant(self, project, who, level=2, end="default", limit=None, settings=None,
              rules="", models=None, max_effort=None, language=None, control=False,
              model_policy=None, reserve=None, usage=None):
        p, profile = self.get("project", project), self.profile()
        email = self.resolve(who)
        owner = email in profile["owners"]
        require(not control or owner, "owner control channel only")
        require(not p["stopped"], "reopen the stopped project before granting")
        require(owner or (type(level) is int and level in (1, 2, 3)), "invalid guest role")
        level = 4 if owner else level
        require(not any(g["email"] == email and not g["disabled"] for g in self.rows("grant", project)),
                "extend or revoke existing grant first")
        cfg = validate({**p["cfg"], **(settings or {})})
        if reserve is not None:
            cfg["quota"] = self.quota_plan(usage, reserve, cfg["quota"])["quota"]
        require(cfg["group"] == p["cfg"]["group"], "group settings belong to the project")
        if end == "default":
            end = self.now + cfg["personal_hours" if owner else "guest_hours"] * 3600
        require(end is None or type(end) is int and end > self.now, "invalid cutoff time")
        require(limit is None or type(limit) is int and limit > 0, "invalid task limit")
        require(max_effort is None or max_effort in EFFORTS, "invalid reasoning ceiling")
        require(models is None or isinstance(models, list), "expected list of model IDs")
        if model_policy is None:
            model_policy = "full" if owner else ("allowlist" if models and max_effort else "review")
        require(model_policy in ("disabled", "review", "allowlist", "full"), "invalid model policy")
        require(model_policy != "allowlist" or (models and max_effort), "models and max_effort required")
        require(type(control) is bool, "control must be a boolean")
        contact = self.get("contact", email, True) or {}
        g = dict(id=uid("G"), project=project, email=email, level=level, cfg=cfg,
                 start=self.now, end=end, limit=limit, count=0, disabled=False, control=control,
                 language=language or contact.get("language"), rules=rules,
                 models=[safe(x) for x in models or []], max_effort=max_effort,
                 model_policy=model_policy, reserve=reserve, quota_hold=False, warned=False)
        self.event(project, "grant", g["id"])
        self.put("project", dict(p, last=self.now))
        return self.put("grant", g)

    def _inbox(self, project, *, persist=False):
        """Expire unaccepted requests at the cutoff. Reports can project this without writes."""
        mail = self.rows("mail", project)
        expired = {g["id"] for g in self.rows("grant", project)
                   if availability(g, self.now) == "expired"}
        for m in mail:
            if m["state"] in ("new", "review") and m["grant"] in expired:
                m["state"] = "expired"
                if persist:
                    self.put("mail", m)
        return mail

    def manage(self, op, grant=None, project=None, end=None):
        """Desktop authority only. A stopped project never revives old grants."""
        if op in ("extend", "revoke"):
            g = self.get("grant", grant)
            project = g["project"]
            require(not g["disabled"], "inactive grant")
        else:
            require(op in ("shutdown", "reopen") and project, "expected shutdown or reopen")
        p = self.get("project", project)
        if op == "extend":
            require(type(end) is int and end > self.now, "future cutoff required")
            if g["end"] is not None and self.now >= g["end"]:
                self._inbox(project, persist=True)
                g["intake_start"] = self.now
            self.put("project", dict(p, last=self.now))
            g.update(end=end, warned=False)
            for o in self.rows("out", project):
                if (o["grants"] == [grant] and o.get("expiry")
                        and o["state"] in ("ready", "review", "approved")):
                    self.put("out", dict(o, state="cancelled", reason="deadline changed"))
            return self.put("grant", g)
        self.event(project, op, grant or project)
        if op == "reopen":
            require(p["stopped"], "project not stopped")
            require(not p["automation"], "verify removal of the previous schedule first")
            p.update(stopped=False, last=self.now, automation=None)
            return self.put("project", p)
        affected = [g] if op == "revoke" else self.rows("grant", project)
        for item in affected:
            item["disabled"] = True
            self.put("grant", item)
        ids = {a["id"] for a in affected}
        for m in self.rows("mail", project):
            if m["grant"] in ids and m["state"] in ("new", "review"):
                self.put("mail", dict(m, state="cancelled"))
        for job in self.rows("task", project):
            if job["grant"] in ids and job["state"] in ACTIVE:
                job.update(state="cancelled", updated=self.now)
                self.put("task", job)
        for draft in self.rows("out", project):
            if ids.intersection(draft["grants"]) and draft["state"] in ("approved", "review", "ready"):
                draft["state"] = "cancelled"
                self.put("out", draft)
        if op == "shutdown":
            p["stopped"] = True
            p["next_due"] = None
            self.put("project", p)
        return {"op": op, "disabled": sorted(ids), "automation": p.get("automation")}

    def bind(self, project, thread, grants):
        """Bind only actual Gmail thread IDs obtained at receipt or confirmed send."""
        safe(thread)
        p = self.get("project", project)
        old = self.get("binding", thread, True)
        require(not old or old["project"] == project, "different project owns this conversation")
        require(not old or set(grants) <= set(old["grants"]), "start a new thread for new participants")
        require(p["cfg"]["group"] or len(grants) == 1, "private conversation")
        if not old:
            self.put("binding", dict(id=thread, project=project, grants=grants))

    def ingest(self, message, project=None):
        """Verify before returning content. Ambiguity leaves the message unclaimed."""
        profile = self.profile()
        mid = safe(message.get("id"))
        if self.get("sent", mid, True):
            return {"skip": "outbound"}
        if self.get("mail", mid, True):
            return {"skip": "recorded"}
        if self.get("verification_thread", message.get("thread_id"), True):
            return {"skip": "verification_only"}
        m = verify(message, profile["mailbox"])
        require(0 < m["time"] <= self.now + 60, "invalid Gmail receipt time")
        binding = self.get("binding", m["thread"], True)
        if m["sent"]:
            require(not any(o["state"] == "sending" for o in self.rows("out")),
                    "reconcile pending sends before processing self-mail")
        choices = [g for g in self.rows("grant") if g["email"] == m["sender"]
                   and max(g.get("intake_start", g["start"]), g.get("welcome_at", 0)) <= m["time"]
                   and availability(g, m["time"]) == "active"
                   and availability(g, self.now) == "active"
                   and (g["cfg"].get("thread_mode") != "invitation"
                        or (binding and g.get("welcome_thread") == m["thread"]))
                   and (not binding or g["id"] in binding["grants"])]
        if not choices:
            return {"skip": "not_authorized"}
        if len(choices) > 1:
            return {"skip": "ambiguous", "id": mid, "projects": [x["project"] for x in choices]}
        g = choices[0]
        if project and g["project"] != project:
            return {"skip": "other_project"}
        project = g["project"]
        p = self.get("project", project)
        require(not p["stopped"], "project stopped")
        if not m["sent"] and not p["cfg"]["group"]:
            direct_recipient(message, profile["mailbox"], profile["sender"])
        self.bind(project, m["thread"], [g["id"]])
        m.update(grant=g["id"], project=project, state="new", shortcut=command(m["text"]), task=None)
        p.update(last=self.now)
        self.put("project", p)
        self.event(project, "received", mid)
        self.put("mail", m)
        return {"mail": m, "authorization": g, "scope": p["scope"]}

    def tick(self, project, limits=None, check_id=None, resume=False, usage=None):
        """Plan one wake. A caller-supplied wake ID excludes repeated checkpoint reads."""
        p = self.get("project", project)
        cfg = p["cfg"]
        if usage is not None:
            require(limits is None, "supply usage or limits")
            limits = usage
        require(type(resume) is bool, "invalid resume flag")
        if check_id is not None and not p["stopped"]:
            check_id = safe(check_id, "wake ID")
            if not self.con.execute("SELECT 1 FROM events WHERE project=? AND detail=? LIMIT 1",
                                    (project, "check " + check_id)).fetchone():
                self.event(project, "check", check_id)
                p.update(checks=p.get("checks", 0)+1, last_checked=self.now)
        result = {"thread": p["thread"], "automation": p["automation"], "actions": [],
                  "outbox": [], "quota": {}, "unclassified": [], "query": [], "pending": [],
                  "threads": [], "checks": p.get("checks", 0), "recovery": [], "changes": []}
        tasks = self.rows("task", project)
        out = self.rows("out", project)
        uncertain = [o["id"] for o in out if o["state"] == "sending"]
        result["reconcile"] = uncertain
        urgent, waiting, active, remaining = False, False, False, []
        invitees, owners = [], []
        for g in self.rows("grant", project):
            if g["disabled"] or p["stopped"]:
                continue
            key = g["id"]
            status = availability(g, self.now)
            routed = g["cfg"].get("thread_mode") != "invitation" or g.get("welcome_thread")
            queue = [t for t in tasks if t["grant"] == key and t["state"] in ACTIVE]
            if g["level"] < 4:
                invitees.append((g, status))
            if status == "expired" and not queue:
                continue
            active |= status != "expired"
            c = g["cfg"]
            if g.get("reserve") is not None:
                for duration in observations(limits, self.now)[0]:
                    if duration.isdigit() and not duration.startswith("0"):
                        c["quota"].setdefault(duration, g["reserve"])
            gate = self.gate(g, limits)
            previous = g["quota_hold"]
            if gate["pause"]:
                g["quota_hold"] = True
            elif c["auto_resume"] and status == "active":
                g["quota_hold"] = False
            if previous != g["quota_hold"]:
                result["changes"].append(["hold" if g["quota_hold"] else "resumed", key])
            if g["quota_hold"] or gate["unknown"]:
                result["quota"][key] = {**gate, "hold": g["quota_hold"]}
            self.put("grant", g)
            if (g["level"] == 4 and status == "active" and c["notify"] == "summary"
                    and routed and not g["quota_hold"]):
                owners.append(g)
            if status == "active" and not uncertain and not (g["quota_hold"] and g["level"] < 4):
                if c.get("thread_mode") == "invitation":
                    thread = g.get("welcome_thread")
                    if thread and thread not in result["threads"]:
                        result["threads"].append(thread)
                else:
                    route = "in:sent " if g["email"] == self.profile()["mailbox"] else ""
                    start = g.get("intake_start", g["start"])
                    result["query"].append(f'{route}from:{g["email"]} after:{start - 1} -in:spam -in:trash')
            if g["end"] and status != "expired":
                remaining.append(g["end"] - self.now)
                if routed and c["warn"] and c["notify"] != "silent" and not g["warned"]:
                    until = g["end"] - self.now - c["warn"] * 60
                    if until > 0:
                        remaining.append(until)
                    elif (status == "active" and not g["quota_hold"] and not window(c["quiet"], self.now)
                          and not any(o["dedup"] == [key, "status", f'expiry-{key}-{g["end"]}']
                                      and o["state"] != "cancelled" for o in out)):
                        result["actions"].append(["expiry", key])
            for t in queue:
                tid = t["id"]
                if t["state"] == "delivering":
                    batches = [o for o in out if o["task"] == tid and o["kind"] == "delivery"
                               and o["revision"] == t["revision"] and o["state"] not in ("cancelled","denied")]
                    sent = {o["batch"] for o in batches if o["state"] == "sent"}
                    if any(o["state"] == "sending" for o in batches):
                        continue
                    if batches and sent == set(range(batches[0]["total"])):
                        result["recovery"].append(["complete", tid])
                        continue
                if availability(g, self.now, draining=True) == "expired":
                    result["actions"].append(["archive", tid])
                    t.update(state="expired", updated=self.now)
                    self.put("task", t)
                    continue
                if g["quota_hold"] or status == "outside_hours":
                    result["actions"].append(["hold", tid])
                    if status == "expired":
                        result["actions"].append(["owner_needed", tid])
                    continue
                if status == "expired" and t["state"] in ("paused", "waiting"):
                    result["actions"].append(["owner_needed", tid])
                    continue
                active = True
                if status == "expired" and c["grace"] is not None:
                    remaining.append(g["end"] + c["grace"] * 60 - self.now)
                if t["state"] == "running":
                    urgent = True
                    if resume:
                        result["recovery"].append(["check_worker", tid])
                    if t["lease"] <= self.now:
                        result["actions"].append(["check_recovery", tid])
                    elif self.now >= t["due"] and not resume:
                        result["actions"].append(["progress", tid])
                    else:
                        remaining.append(t["due"] - self.now)
                elif t["state"] == "waiting":
                    waiting = True
                    if t["remind"]:
                        if self.now >= t["remind"]:
                            result["actions"].append(["reminder", tid])
                        else:
                            remaining.append(t["remind"] - self.now)
                elif t["state"] == "delivering":
                    urgent = True
                    if not batches or len(batches) < batches[0]["total"]:
                        result["recovery"].append(["inspect_delivery", tid])
                elif t["state"] == "queued":
                    urgent = True
                    result["actions"].append(["run", tid])
        result["actions"].sort(key=lambda entry: -next((t["priority"] for t in tasks if t["id"] == entry[1]), 0))
        if not p["stopped"]:
            result["outbox"] = [[o["id"], o["state"]] for o in out
                                if o["state"] in ("ready", "review", "approved", "sending")]
            mail = self._inbox(project, persist=True)
            result["pending"] = [m["id"] for m in mail
                                 if m["state"] == "review" and not self.get("grant", m["grant"])["disabled"]]
            result["unclassified"] = [m["id"] for m in mail if m["state"] == "new"]
        if invitees and all(s == "expired" for _, s in invitees) and not uncertain and not any(
                t["state"] in ACTIVE and any(t["grant"] == g["id"] for g, _ in invitees) for t in tasks):
            for owner in owners:
                event = self.summary_event(project)
                if not any(o["dedup"] == [owner["id"], "summary", event] and o["state"] != "cancelled"
                           for o in out) and not window(owner["cfg"]["quiet"], self.now):
                    result["actions"].append(["summary", owner["id"]])
        cadence = interval(cfg["poll"], self.now - p["last"], urgent, waiting)
        for delta in remaining:
            if delta > 0:
                cadence = min(cadence, max(1, delta // 60))
        result["next_minutes"] = cadence if active else None
        result["quiet"] = window(cfg["quiet"], self.now)
        p["next_due"] = self.now + cadence*60 if active else None
        self.put("project", p)
        result["schedule"] = ("maintain" if p["automation"] else "missing") if active else (
            "delete" if p["automation"] else "none")
        return result

    def resume_quota(self, grant, limits):
        """An explicit desktop release for a hold with automatic recovery disabled."""
        g = self.get("grant", grant)
        require(g["quota_hold"] and availability(g, self.now) == "active", "no active quota hold")
        gate = self.gate(g, limits)
        require(not gate["pause"] and not gate["unknown"], "quota still blocked or unknown")
        g["quota_hold"] = False
        self.put("grant", g)
        self.event(g["project"], "resume_quota", grant)
        return dict(grant=grant, hold=False)

    def schedule_removed(self, project, automation, confirmed=False):
        p = self.get("project", project)
        require(confirmed is True and p["automation"] == safe(automation), "verify exact deleted schedule")
        require(p["stopped"] or (not any(availability(g, self.now) in ("active", "outside_hours")
                for g in self.rows("grant", project)) and p.get("next_due") is None), "monitoring still active")
        p.update(automation=None, next_due=None)
        self.put("project", p)
        self.event(project, "unscheduled", automation)
        return {"removed": automation}

    def prune(self, project):
        p = self.get("project", project)
        cutoff = self.now - p["cfg"]["retention_days"] * 86400
        ids = {t["id"] for t in self.rows("task", project) if t["state"] in ACTIVE}
        removed = 0
        retained = {o["mail"] for o in self.rows("out", project)
                    if o["state"] in ("ready", "review", "sending", "approved")}
        for m in self._inbox(project, persist=True):
            if (m["time"] < cutoff and m.get("task") not in ids and m["id"] not in retained
                    and m["state"] not in ("review", "new")):
                if not m.get("redacted"):
                    m.update(text="", subject="", attachments=[], shortcut=None, redacted=True)
                    self.put("mail", m)
                    removed += 1
        for o in self.rows("out", project):
            if o["state"] in ("sent", "cancelled", "denied") and o["created"] < cutoff:
                if o["kind"] == "welcome" and o["state"] == "sent":
                    if any(availability(self.get("grant", key), self.now) in ("active", "outside_hours")
                           for key in o["grants"]):
                        if "body" in o:
                            o["reply_subject"] = o["body"]["subject"]
                    else:
                        o.pop("reply_subject", None)
                o.pop("body", None)
                self.put("out", o)
        self.con.execute("DELETE FROM events WHERE project=? AND ts<?", (project, cutoff))
        import inbound
        entries = self.rows("mail", project)
        eligible = [m["id"] for m in entries if m.get("redacted")]
        deleted = inbound.cleanup(p["root"], eligible, p["cfg"]["retention_days"])
        return {"redacted": removed, "removed": deleted}
