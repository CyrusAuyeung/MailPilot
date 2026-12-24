"""Private desktop view and participant-scoped delivery history."""
from datetime import datetime

from policy import ACTIVE, availability, require


def totals(mail, tasks, out):
    return dict(received=len(mail), done=sum(t["state"] == "done" for t in tasks),
                files=sum(len(o["files"]) for o in out if o["state"] == "sent"),
                approvals=sum(x["state"] == "review" for x in mail + out))


def _cell(value):
    return str(value).replace("|", "｜").replace("\n", " ").replace("\r", " ").replace("<", "＜")


def _panel(d, zh):
    def label(cn, en):
        return cn if zh else en

    states = {"active": "有效", "expired": "已到期", "revoked": "已撤销",
              "paused": "已暂停", "running": "执行中", "waiting": "等回复", "queued": "排队中",
              "delivering": "交付中", "outside_hours": "非工作时间", "held": "额度暂停"}
    def state(key):
        return states.get(key, key) if zh else key

    checks, count = d["checks"], d["open_tasks"]
    mode = label("已停止", "Stopped") if d["stopped"] else (
        label("已登记定时任务", "Schedule registered") if d["automation"] else label("无定时任务", "Unscheduled"))
    lines = [f'### {_cell(d["project"])}', mode + label(f"　检查 {checks} 次　未完成 {count} 项",
             f"   {checks} checks, {count} open tasks"), "",
             label("| 参与者 | 权限 | 剩余时间 | 已完成 | 状态 |", "| Participant | Role | Time left | Done | State |"),
             "|---|---|---|---|---|"]
    quotas = set()
    for g in d["grants"]:
        seconds = g["remaining_seconds"]
        left = label("不限", "No end") if seconds is None else f"{(seconds+59)//60} min"
        role = label("主人", "Owner") if g["level"] == 4 else f'L{g["level"]}'
        if g["control"]:
            role += label("（管理）", " (control)")
        status = state(g["state"])
        if g["hold"] and (g["state"] == "active" or g["open"]):
            status = state("held")
        elif g["activity"]:
            status = " / ".join(state(s) for s in g["activity"])
            if g["state"] != "active":
                status = state(g["state"]) + " / " + status
        lines.append(f'| {_cell(g["name"])} | {role} | {left} | {g["done"]} | {status} |')
        for k, w in g["windows"].items():
            if g["state"] in ("active", "outside_hours") or g["open"]:
                quotas.add((int(k), w["reserve"], w["remaining"], w["headroom"]))
    lines.append("")
    for t in d["tasks"]:
        if t["state"] in ACTIVE:
            lines.append(f'- {t["id"]}　{state(t["state"])}　{_cell(t["title"])}')
    for a in d["pending"]:
        lines.append(f'- {label("待审批","Review")}　{_cell(a["who"])}　{_cell(a["title"])}　{_cell(a["id"])}')
    for k, floor, left, room in sorted(quotas):
        name = {300: label("5 小时", "5 hours"), 10080: label("每周", "Weekly")}.get(k, f"{k} min")
        if left is None:
            msg = label(f"数据未知，保留 {floor}%", f"Unknown, reserve {floor}%")
        else:
            msg = label(f"剩余 {left:g}%，保留 {floor}%，距保护线 {room:g} 个百分点",
                        f"{left:g}% left, {floor}% reserved, margin {room:g} pp")
        lines.append(f"- {name}　{msg}")
    if d["unresolved"]:
        lines.append(label("发件待核对，先查已发送。", "Check Sent before further delivery."))
    if d["model"]:
        info = d["model"]
        pair = info["choice"]
        lines.append(label("模型申请　", "Model request  ") +
                     f'{_cell(pair["model"])} ({_cell(pair["effort"])})　{info["state"]}')
    return "\n".join(lines)


class Reporting:
    def versions(self, grant, task=None):
        g = self.get("grant", grant)
        rows = []
        for o in self.rows("out", g["project"]):
            if (grant not in o["grants"] or o["kind"] != "delivery" or o["state"] != "sent"
                    or (task and o["task"] != task)):
                continue
            rows.append(dict(task=o["task"], label=o.get("label"), version=o["version"],
                             batch=o["batch"], total=o["total"], sent_at=o["sent_at"],
                             files=[f["name"] for f in o["files"]]))
        return sorted(rows, key=lambda row: (row["sent_at"], row["batch"]))

    def summary_counts(self, project):
        return totals(self._inbox(project), self.rows("task", project), self.rows("out", project))

    def dashboard(self, project=None, limits=None, format="json", language=None):
        require(format in ("json", "markdown"), "expected json or markdown")
        result = []
        today = datetime.fromtimestamp(self.now).date()
        def current(ts):
            return datetime.fromtimestamp(ts).date() == today
        for p in self.rows("project"):
            key = p["id"]
            if project and key != project:
                continue
            mail, jobs, out = self._inbox(key), self.rows("task", key), self.rows("out", key)
            grants, pending, names = [], [], {}
            for g in self.rows("grant", key):
                gid, end = g["id"], g["end"]
                name = (self.get("contact", g["email"], True) or {}).get("name", g["email"])
                names[gid] = name
                own = [t for t in jobs if t["grant"] == gid]
                gate = self.gate(g, limits)
                grants.append(dict(email=g["email"], name=name, level=g["level"], id=gid,
                    control=g["control"], state=availability(g, self.now), end=end, count=g["count"],
                    remaining_seconds=0 if g["disabled"] else None if end is None else max(0,end-self.now),
                    limit=g["limit"], hold=g["quota_hold"] or (limits is not None and gate["pause"]),
                    done=sum(t["state"] == "done" for t in own), open=sum(t["state"] in ACTIVE for t in own),
                    activity=sorted({t["state"] for t in own if t["state"] in ACTIVE}),
                    windows=gate["windows"], model_policy=g.get("model_policy")))
            for item in mail + out:
                if item["state"] == "review":
                    people = item.get("grants") or [item["grant"]]
                    pending.append(dict(id=item["id"], who=", ".join(names[i] for i in people),
                        title=item.get("title") or item.get("body", {}).get("subject") or item.get("kind", ""),
                        choice=item.get("choice"), task=item.get("task")))
            tasks = [{k: t[k] for k in ("id","state","grant","title","revision")} for t in jobs]
            counts = totals(mail, jobs, out)
            d = dict(project=key, thread=p["thread"], grants=grants, tasks=tasks, pending=pending,
                     stopped=p["stopped"], automation=p["automation"], checks=p.get("checks", 0),
                     last_checked=p.get("last_checked"), next_due=p.get("next_due"),
                     open_tasks=sum(g["open"] for g in grants), totals=counts,
                     unresolved=[o["id"] for o in out if o["state"] == "sending"],
                     received=sum(current(m["time"]) for m in mail),
                     done=sum(t["state"] == "done" and current(t["updated"]) for t in jobs),
                     files=sum(len(o["files"]) for o in out if o["state"] == "sent" and current(o["sent_at"])),
                     approvals=counts["approvals"])
            d["model"] = self.model_status(key)
            zh = (language or p["cfg"]["language"]).lower().startswith("zh")
            result.append(_panel(d, zh) if format == "markdown" else d)
        return "\n\n".join(result) if format == "markdown" else result
