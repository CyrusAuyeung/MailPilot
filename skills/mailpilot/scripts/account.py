"""Normalize the desktop host's observations without storing connector responses."""
from inbound import address
from policy import quota_gate, require, validate


def identity(sending, profile_email=None):
    require(isinstance(sending, list) and all(isinstance(s, dict) for s in sending),
            "expected Gmail send_as list")
    primary = [address(s.get("send_as_email")) for s in sending if s.get("is_primary") is True]
    require(len(primary) == 1, "expected one primary Gmail sender")
    aliases = {address(s.get("send_as_email")) for s in sending
               if s.get("verification_status") == "accepted"} - set(primary)
    profile = address(profile_email) if profile_email else None
    return dict(mailbox=primary[0], aliases=sorted(aliases), profile_email=profile,
                needs_confirmation=bool(profile and profile != primary[0]))


def observations(usage, now):
    """Accept a duration map, one Codex limit, or the complete host response."""
    if not isinstance(usage, dict):
        return {}, None
    if all(isinstance(k, str) and k.isdigit() for k in usage):
        return {k: v for k, v in usage.items() if isinstance(v, dict)}, None
    by_id = usage.get("rateLimitsByLimitId")
    source = by_id.get("codex") if isinstance(by_id, dict) else None
    if source is None:
        source = usage.get("rateLimits", usage)
    if not isinstance(source, dict) or source.get("limitId") not in (None, "codex"):
        return {}, None
    windows = {}
    for name in ("primary", "secondary"):
        item = source.get(name)
        duration = item.get("windowDurationMins") if isinstance(item, dict) else None
        if type(duration) is not int or duration <= 0:
            continue
        key = str(duration)
        entry = dict(usedPercent=item.get("usedPercent"), resetsAt=item.get("resetsAt"))
        old = windows.get(key)
        if old:
            if quota_gate({key: 0}, {key: entry}, True, now)["unknown"]:
                continue
            if (not quota_gate({key: 0}, {key: old}, True, now)["unknown"]
                    and entry["usedPercent"] <= old["usedPercent"]):
                continue
        windows[key] = entry
    return windows, source.get("planType")


def report(policy, usage, guest, now):
    limits, plan = observations(usage, now)
    gate = quota_gate(policy, limits, guest, now)
    rows = {}
    for key, floor in policy.items():
        value = limits.get(key, {})
        left = None if key in gate["unknown"] else 100 - value["usedPercent"]
        rows[key] = dict(remaining=left, reserve=floor, headroom=None if left is None else left-floor,
                         resetsAt=value.get("resetsAt"))
    return dict(**gate, windows=rows, plan=plan)


class Account:
    def identity(self, sending, profile_email=None):
        return identity(sending, profile_email)

    def quota_plan(self, usage, reserve=20, existing=None, required=None):
        """Propose a new grant's policy. Preserve confirmed windows on telemetry gaps."""
        require(type(reserve) is int and 0 <= reserve <= 100, "invalid reserve percentage")
        require(existing is None or isinstance(existing, dict), "expected existing quota policy")
        policy = validate({"quota": existing or {}})["quota"].copy()
        limits, plan = observations(usage, self.now)
        require(required is None or isinstance(required, list), "expected duration list")
        known = set(limits) | set(policy)
        for value in required or []:
            require(type(value) is int and value > 0, "invalid duration")
            known.add(str(value))
        if plan == "pro":
            known.add("10080")
        for key in sorted(known):
            policy[key] = max(policy.get(key, 0), reserve)
        require(policy, "no confirmed quota windows, check account limits")
        validate({"quota": policy})
        return dict(quota=policy, limits=limits, **report(policy, usage, True, self.now))

    def gate(self, g, limits):
        policy = g["cfg"]["quota"].copy()
        if g.get("reserve") is not None:
            for key in observations(limits, self.now)[0]:
                policy.setdefault(key, g["reserve"])
        return report(policy, limits, g["level"] != 4, self.now)
