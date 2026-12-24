"""Freeze the exact outbound body, recipients and files before a Gmail call."""
from pathlib import Path
import re

import delivery
from ledger import uid
from policy import availability, require, safe, window
from work import Work
from receipts import Reconciliation


class Pilot(Reconciliation, Work):
    def summary_event(self, project):
        recipients = [g for g in self.rows("grant", project) if g["level"] < 4]
        if not recipients:
            return "summary-owner-0"
        last = max(recipients, key=lambda g: (g["end"] or g["start"], g["id"]))
        return f'summary-{last["id"]}-{last["end"]}-{len(recipients)}'

    def notice(self, grant, kind, content=None, mail=None):
        """Prepare an authorized reminder or private summary for normal claim and receipt."""
        g = self.get("grant", grant)
        require(kind in ("expiry", "summary"), "unknown notice")
        if kind == "expiry":
            require(g["end"] and g["cfg"]["warn"] and not g["warned"]
                    and self.now >= g["end"] - g["cfg"]["warn"] * 60, "reminder not due")
            event = f'expiry-{grant}-{g["end"]}'
        else:
            event = self.summary_event(g["project"])
        require(g["cfg"]["notify"] != "silent", "notifications disabled")
        return self.prepare(grant, "status" if kind == "expiry" else kind, content or {},
                            mail=mail, event=event)

    def _label(self, task, grant, batch_rows):
        if batch_rows:
            return batch_rows[0].get("label") or "v1"
        previous = task["previous"]
        number = 1
        root = task["id"]
        while previous:
            parent = self.get("task", previous)
            if parent["grant"] != grant:
                break
            root = previous
            if parent["state"] == "done":
                number += 1
            previous = parent["previous"]
        if task["state"] == "delivering":
            # A revision can branch from an earlier result. Count other branches and
            # partially delivered revisions so two different releases never share a label.
            children = {}
            for t in self.rows("task", task["project"]):
                if t["grant"] == grant:
                    children.setdefault(t["previous"], []).append(t["id"])
            family, pending = set(), [root]
            while pending:
                current = pending.pop()
                if current not in family:
                    family.add(current)
                    pending.extend(children.get(current, []))
            for o in self.rows("out", task["project"]):
                if (o["kind"] == "delivery" and o["task"] in family and o.get("label")
                        and o["state"] not in ("cancelled", "denied")):
                    number = max(number, int(o["label"][1:]) + 1)
        return f"v{number}"

    def prepare(self, grant, kind, content, task=None, mail=None, event=None, version=None,
                batch=0, group=None, review=False):
        g = self.get("grant", grant)
        p = self.get("project", g["project"])
        cfg = g["cfg"]
        recipients = list(dict.fromkeys([grant, *(group or [])]))
        require(len(recipients) == 1 or cfg["group"], "private project")
        require(kind in delivery.KINDS and isinstance(content, dict), "unknown message type")
        require(not (set(content) - {"model", "effort", "body", "title", "lang", "hint",
                    "labels", "options", "sections", "links", "subject", "guide"}), "unknown content field")
        if kind in ("approval", "summary"):
            require(g["level"] == 4 and len(recipients) == 1, "private owner report")
        t = self.get("task", task) if task else None
        if t:
            require(t["grant"] == grant and t["project"] == p["id"], "wrong task recipient")
        if kind in ("delivery", "progress", "question", "reminder"):
            require(t, "task required")
        m = self.get("mail", mail) if mail else None
        if m:
            require(m["grant"] == grant and m["state"] not in ("new", "ignored"),
                    "classify this sender's mail first")
            require(not t or m["task"] == task, "unrelated task")
            binding = self.get("binding", m["thread"])
            require(set(recipients) == set(binding["grants"]), "start fresh to change recipients")
        if kind == "ack":
            require(m and cfg["ack"] != "off", "no acknowledgement requested")
            event = mail
        elif kind == "welcome":
            require(not mail and not task, "send a fresh invitation")
            event = grant
        elif kind == "delivery":
            require(t["state"] == "delivering", "finish work before delivery")
            event = f"{task}-{t['revision']}-{batch}"
        elif kind in ("progress", "reminder", "question"):
            event = f"{task}-{t['revision']}-{t.get('due') if kind == 'progress' else t.get('remind')}"
        else:
            event = safe(event or mail, "unique event key")
        dedup = [grant, kind, event]
        require(not any(o["dedup"] == dedup and o["state"] not in ("cancelled", "denied")
                        for o in self.rows("out", p["id"])), "already prepared or delivered")
        members = [self.get("grant", x) for x in recipients]
        require(all(x["project"] == p["id"] for x in members), "unrelated audience")
        files, total, originals = [], 1, []
        label, original_task = None, None
        if version:
            require(kind == "delivery" or (kind == "reply" and m), "files require scoped delivery")
            manifest = delivery.verify(p["root"], version)
            originals = manifest["files"]
            if kind == "reply":
                prior = next((old for old in self.rows("out", p["id"])
                              if old["version"] == version and old["state"] == "sent"
                              and old["kind"] == "delivery" and old["originals"] == originals
                              and set(recipients) <= set(old["grants"]) and old["batch"] == batch), None)
                require(prior and m["state"] == "accepted" and m.get("intent") == "query",
                        "only resend a prior delivery for an accepted request")
                original_task = prior["task"]
                label = prior.get("label") or self._label(self.get("task", original_task), grant, [])
                dedup[-1] = f"{event}-{version}-{batch}"
                require(not any(o["dedup"] == dedup and o["state"] not in ("cancelled", "denied")
                                for o in self.rows("out", p["id"])), "resend already queued")
            total = max(1, len(manifest["emails"]))
            require(type(batch) is int and 0 <= batch < total, "invalid batch")
            files = (manifest["emails"] or [[]])[batch]
            for member in members:
                c = member["cfg"]
                require(sum(f["size"] for f in files) <= c["max_bytes"], "attachment budget exceeded")
                require(not c["extensions"] or all(Path(f["name"]).suffix.lower() in c["extensions"]
                                                   for f in manifest["files"]), "disallowed type")
            if manifest["drive"] and batch == 0:
                require(sorted(x["name"] for x in content.get("links", [])) ==
                        sorted(x["name"] for x in manifest["drive"]), "verify all Drive shares first")
        else:
            require(batch == 0, "no attachments")
        if kind == "delivery":
            batches = []
            for old in self.rows("out", p["id"]):
                if (old["task"] == task and old["kind"] == kind and old["revision"] == t["revision"]
                        and old["state"] not in ("cancelled", "denied")):
                    require(old["version"] == version and old["grants"] == recipients and
                            old["originals"] == originals, "cannot mix versions or audiences")
                    batches.append(old)
            label = self._label(t, grant, batches)
        if content.get("links"):
            require(all(x["cfg"]["drive"] for x in members), "Drive not authorized")
        lang = content.get("lang") or g["language"]
        if not lang and m and g["level"] != 4 and not m["shortcut"]:
            if re.search(r"[\u4e00-\u9fff]", m["text"]):
                lang = "zh"
            elif re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}", m["text"]):
                lang = "en"
        expiry = kind == "status" and event == f'expiry-{grant}-{g["end"]}'
        msg = {**content, "project": p["id"], "task": original_task or task, "kind": kind, "files": files,
               "version": label, "batch": batch, "total": total, "level": g["level"],
               "control": g["control"], "approval": cfg["approval"], "end": g["end"],
               "guide": content.get("guide", True) and len(recipients) == 1,
               "expiry": expiry, "grace": cfg["grace"], "device": cfg["device"],
               "lang": lang or cfg["language"]}
        if kind == "summary":
            msg["counts"] = self.summary_counts(g["project"])
        parent_id, parent_thread = None, None
        if m and m["subject"]:
            parent_id, parent_thread = m["id"], m["thread"]
            msg["subject"] = m["subject"]
        elif not m and kind != "welcome" and cfg.get("thread_mode") == "invitation" and g.get("welcome_thread"):
            welcome = next((o for o in self.rows("out", p["id"]) if o["kind"] == "welcome"
                            and o["state"] == "sent" and o["thread"] == g["welcome_thread"]
                            and set(o["grants"]) == set(recipients)), None)
            require(welcome, "choose a verified parent for this audience")
            parent_id, parent_thread = welcome["gmail_id"], welcome["thread"]
            msg["subject"] = welcome.get("body", {}).get("subject") or welcome.get("reply_subject")
            require(msg["subject"], "choose a verified parent with a subject")
        if cfg["mail_style"] == "html":
            msg["compact"] = False
        needs_review = review or (kind in ("delivery", "reply") and any(
            x["level"] < 4 and x["cfg"]["approval"] == "delivery" for x in members))
        o = dict(id=uid("O"), project=p["id"], grants=recipients, to=[x["email"] for x in members],
                 kind=kind, task=task, mail=mail, dedup=dedup, version=version, files=files,
                 label=label, original_task=original_task, expiry=expiry,
                 parent_id=parent_id, parent_thread=parent_thread,
                 total=total, batch=batch, originals=originals, body=delivery.render(msg), created=self.now,
                 revision=t["revision"] if t else None, state="review" if needs_review else "ready")
        self.check_out(o)
        return self.put("out", o)

    def check_out(self, o):
        p = self.get("project", o["project"])
        require(not p["stopped"], "project stopped")
        t = self.get("task", o["task"]) if o["task"] else None
        if t:
            require(t["state"] not in ("cancelled", "expired", "paused")
                    and t["revision"] == o["revision"], "task or revision changed")
            if o["kind"] == "delivery":
                require(t["state"] == "delivering", "not ready for delivery")
            if o["kind"] == "reminder":
                require(t["state"] == "waiting" and t["remind"] and self.now >= t["remind"],
                        "reminder not due")
            if o["kind"] == "progress":
                require(t["state"] == "running", "not running")
        for key in o["grants"]:
            g = self.get("grant", key)
            drain = bool(t and t["grant"] == key and o["kind"] in ("delivery", "progress"))
            require(availability(g, self.now, drain) == "active", "recipient inactive")
        if o["version"]:
            plan = delivery.verify(p["root"], o["version"])
            require(plan["files"] == o["originals"], "frozen originals changed")
            require(o["files"] == (plan["emails"] or [[]])[o["batch"]], "delivery changed")
        return p

    def claim(self, out, limits=None):
        """A sending record is uncertain until reconciled. Never auto-retry."""
        o = self.get("out", out)
        require(o["state"] in ("ready", "approved"), "held, sent or unresolved")
        p = self.check_out(o)
        for key in o["grants"]:
            g = self.get("grant", key)
            require(not self.gate(g, limits)["pause"] and not g["quota_hold"], "quota blocked")
            if g["cfg"].get("thread_mode") == "invitation" and o["kind"] != "welcome":
                require(o.get("parent_thread") and o["parent_thread"] == g.get("welcome_thread"),
                        "reply within the verified invitation thread")
        require(not any(other["state"] == "sending" for other in self.rows("out", p["id"])),
                "reconcile pending delivery first")
        cfg = self.get("grant", o["grants"][0])["cfg"]
        if o["kind"] in ("progress", "reminder", "summary", "status"):
            require(not window(cfg["quiet"], self.now), "quiet hours")
        profile = self.profile()
        o.update(state="sending", started=self.now)
        self.put("out", o)
        parts = [{"mime_type": "text/" + ("plain" if k == "text" else "html"), "charset": "utf-8",
                  "body": {"content": o["body"][k]}} for k in ("text", "html")]
        args = dict(to=", ".join(o["to"]), subject=o["body"]["subject"],
                    payload=parts[0] if cfg["mail_style"] == "plain" else
                    {"mime_type": "multipart/alternative", "parts": parts})
        if profile["sender"] != profile["mailbox"]:
            args.update(from_address=profile["sender"], reply_to=profile["sender"])
        if o.get("parent_id"):
            args["reply_message_id"] = o["parent_id"]
        elif o["mail"] and self.get("mail", o["mail"])["subject"]:
            args["reply_message_id"] = o["mail"]
        if o["files"]:
            args["attachment_files"] = [str(Path(p["root"]) / f["path"]) for f in o["files"]]
        return args

    def receipt(self, out, gmail_id, thread):
        """Call after Gmail accepted the message and Sent confirms recipients and files."""
        o = self.get("out", out)
        if o["state"] == "sent" and o["gmail_id"] == gmail_id:
            return {"state": "sent", "id": out}
        require(o["state"] == "sending", "no pending Gmail submission")
        require(not self.get("sent", safe(gmail_id), True), "Gmail id already used")
        if o.get("parent_thread"):
            require(thread == o["parent_thread"], "reply left the expected thread")
        elif o["mail"] and self.get("mail", o["mail"])["subject"]:
            require(thread == self.get("mail", o["mail"])["thread"], "reply left the expected thread")
        if o["kind"] == "welcome":
            require(not self.get("binding", thread, True) and not self.get("verification_thread", thread, True),
                    "invitation needs a fresh thread")
        self.bind(o["project"], thread, o["grants"])
        if o["kind"] == "welcome":
            for key in o["grants"]:
                g = self.get("grant", key)
                require(not g.get("welcome_thread"), "invitation already bound")
                g.update(welcome_thread=thread, welcome_at=o["started"])
                self.put("grant", g)
        self.put("sent", dict(id=gmail_id, out=out, project=o["project"]))
        o.update(gmail_id=gmail_id, thread=thread, sent_at=self.now, state="sent")
        self.put("out", o)
        if o["kind"] in ("reminder", "progress"):
            t = self.get("task", o["task"])
            if t["revision"] == o["revision"]:
                g = self.get("grant", t["grant"])
                if o["kind"] == "reminder":
                    t["remind"] = None
                else:
                    gap = g["cfg"]["personal_progress" if g["level"] == 4 else "guest_progress"]
                    t.update(last_progress=self.now, due=self.now + gap * 60)
                self.put("task", t)
        if o["kind"] == "status" and o["dedup"][-1].startswith("expiry-"):
            g = self.get("grant", o["grants"][0])
            if o["dedup"][-1] == f'expiry-{g["id"]}-{g["end"]}':
                g["warned"] = True
                self.put("grant", g)
        self.event(o["project"], "sent", out)
        return {"state": "sent", "id": out, "gmail_id": gmail_id}

    def discard(self, out, reason, confirmed_absent=False):
        o = self.get("out", out)
        require(o["state"] in ("ready", "approved", "review") or
                (o["state"] == "sending" and confirmed_absent is True),
                "verify Gmail Sent and resolve delivery first")
        o.update(state="cancelled", reason=safe(reason))
        self.put("out", o)
        return {"state": "cancelled", "id": out}
