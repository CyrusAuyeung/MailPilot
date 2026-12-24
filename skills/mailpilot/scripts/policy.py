"""Deterministic policy decisions shared by the skill and local tests."""
from datetime import datetime
import re

DEFAULTS = {
    "language": "en", "device": "local", "poll": "balanced", "parallel": 2,
    "personal_hours": 8, "guest_hours": 4, "personal_progress": 30,
    "guest_progress": 15, "reminder": 30, "warn": 15, "quiet": None,
    "daily": None, "quota": {}, "auto_resume": True, "grace": None,
    "approval": "scope", "ack": "smart", "notify": "summary",
    "mail_style": "smart", "drive": False, "max_bytes": 18 * 1024**2,
    "extensions": [], "retention_days": 30, "group": False, "thread_mode": "invitation",
}
EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
COMMANDS = {
    "help": 1, "status": 1, "tasks": 1, "files": 1, "history": 1,
    "resend": 1, "summary": 1, "permissions": 1, "models": 1, "model": 1,
    "effort": 1, "pause": 2, "resume": 2, "stop": 2, "users": 4,
    "invite": 4, "revoke": 4, "extend": 4, "usage": 4, "shutdown": 4, "dashboard": 4,
}
LEVELS = {"answer": 1, "feedback": 1, "revise": 2, "new": 3,
          "scope": 4, "query": 1, "cancel": 2, "pause": 2, "resume": 2,
          "model": 1, "manage": 4}
MODES = {"approval": ("scope", "each", "delivery"),
         "ack": ("smart", "always", "slow", "off"),
         "notify": ("silent", "summary", "task", "copy"),
         "mail_style": ("smart", "plain", "html"), "thread_mode": ("invitation", "sender")}
ACTIVE = {"queued", "running", "waiting", "paused", "review", "delivering"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe(value, label="value"):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 240
            and not any(ord(c) < 32 for c in value), f"invalid {label}")
    return value.strip()


def minutes(s):
    require(isinstance(s, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", s),
            "expected HH:MM")
    return int(s[:2]) * 60 + int(s[-2:])


def window(value, now):
    """Daily local-time intervals, including intervals that span midnight."""
    if not value:
        return False
    start, end = map(minutes, value)
    local = datetime.fromtimestamp(now)
    current = local.hour * 60 + local.minute
    return start <= current < end if start < end else current >= start or current < end


def validate(settings):
    require(isinstance(settings, dict) and not set(settings).difference(DEFAULTS),
            "unknown setting")
    cfg = {**DEFAULTS, **settings}
    for name, allowed in MODES.items():
        require(cfg[name] in allowed, f"{name} must be one of {allowed}")
    for name in ("language", "device"):
        safe(cfg[name], name)
    for name in ("quiet", "daily"):
        if cfg[name] is not None:
            w = cfg[name]
            require(isinstance(w, list) and len(w) == 2 and minutes(w[0]) != minutes(w[1]),
                    f"invalid {name} window")
    for name in ("personal_hours", "guest_hours", "parallel", "max_bytes", "retention_days",
                 "personal_progress", "guest_progress", "reminder", "warn"):
        require(type(cfg[name]) is int and cfg[name] >= (0 if name in ("reminder", "warn") else 1),
                f"invalid {name}")
    require(cfg["max_bytes"] <= 18 * 1024**2, "use 18 MiB or less")
    for name in ("group", "auto_resume", "drive"):
        require(type(cfg[name]) is bool, f"invalid {name}")
    require(cfg["grace"] is None or type(cfg["grace"]) is int and cfg["grace"] >= 0, "grace minutes")
    require(isinstance(cfg["extensions"], list) and all(
        re.fullmatch(r"\.[a-z0-9]+", x) for x in cfg["extensions"]), "use lowercase extensions")
    require(isinstance(cfg["quota"], dict) and all(
        re.fullmatch("[1-9][0-9]*", k) and type(v) is int and 0 <= v <= 100
        for k, v in cfg["quota"].items()), "quota must map window minutes to minimum percentages")
    require(cfg["poll"] in ("balanced", "fast", "economy") or
            type(cfg["poll"]) is int and cfg["poll"] >= 1, "invalid polling cadence")
    require(type(cfg["warn"]) is int and cfg["warn"] >= 0, "invalid warning time")
    return cfg


def interval(mode, idle_seconds, urgent, waiting=False):
    if isinstance(mode, int):
        return mode
    if mode == "fast":
        return 1 if urgent or waiting or idle_seconds < 900 else 3
    waits = (5, 10, 15, 20, 30) if mode == "economy" else (1, 3, 5, 10, 15)
    step = sum(idle_seconds >= threshold for threshold in (900, 1800, 3600, 7200))
    if waiting:
        step = min(step, 1)
    return waits[0 if urgent else step]


def quota_gate(policy, limits, guest, now):
    """Input is a map of window minutes to usedPercent and optional resetsAt."""
    missing, blocked = [], []
    for duration, floor in policy.items():
        item = limits.get(duration) or {}
        used = item.get("usedPercent")
        reset = item.get("resetsAt")
        if (type(used) not in (float, int) or not 0 <= used <= 100 or
                (reset is not None and (type(reset) not in (int, float) or not reset > now))):
            missing.append(duration)
        elif 100 - used <= floor:
            blocked.append(duration)
    return {"pause": bool(blocked or (guest and missing)), "low": blocked, "unknown": missing}


def availability(g, now, draining=False):
    if g["disabled"]:
        return "revoked"
    if now < g["start"]:
        return "not_started"
    if g["end"] is not None and now >= g["end"]:
        grace = g["cfg"]["grace"]
        if not draining or (grace is not None and now >= g["end"] + grace * 60):
            return "expired"
    if g["cfg"]["daily"] and not window(g["cfg"]["daily"], now):
        return "outside_hours"
    return "active"


def command(text):
    match = re.fullmatch(r"/([a-z]+)(?:[ \t]+([^\r\n]*))?", text.strip(), flags=re.I)
    if not match:
        return None
    name, arg = match[1].lower(), (match[2] or "").strip()
    require(name in COMMANDS, "unknown shortcut")
    return {"name": name, "args": arg, "required": COMMANDS[name]}


def model_request(g, choice, available):
    """Validate an observed host combination, then decide whether approval is required."""
    require(isinstance(choice, dict) and set(choice) == {"model", "effort"}, "bad selection")
    model, effort = choice.get("model"), choice.get("effort")
    require(safe(model, "model") == model and isinstance(available, dict)
            and isinstance(available.get(model), (list, tuple))
            and effort in EFFORTS and effort in available[model],
            "unsupported or unverified model/effort pair")
    policy = g.get("model_policy")
    if policy is None:
        policy = "full" if g["level"] == 4 else "allowlist"
    require(policy in ("review", "allowlist", "full"), "model selection disabled")
    if policy == "full":
        return True
    ceiling = g.get("max_effort")
    return (policy == "allowlist" and model in g.get("models", []) and ceiling in EFFORTS
            and EFFORTS.index(effort) <= EFFORTS.index(ceiling))
