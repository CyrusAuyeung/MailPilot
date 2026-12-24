"""MailPilot for Codex. Local actions only. JSON in, JSON out."""
import argparse
import base64
import inspect
import json
import os
from pathlib import Path
import sqlite3
import sys
import zipfile

from outbox import Pilot
from policy import COMMANDS, DEFAULTS, require

VERSION = "1.4.0"
ACTIONS = ("begin_verify", "verify_sent", "check_verify", "confirm_verify",
           "setup", "profile", "contact", "project", "grant", "manage", "ingest", "classify",
           "review", "confirm_model", "transition", "tick", "dashboard", "prepare", "claim",
           "receipt", "discard", "prune", "show", "history", "resolve",
           "identity", "quota_plan", "resume_quota", "schedule_removed", "reconcile", "versions",
           "notice", "begin_model", "model_status", "begin_restore", "confirm_restore")


def execute(db, action, args):
    require(isinstance(args, dict), "pass a JSON object")
    with db.transaction():
        if action == "show":
            require(args["kind"] in ("mail", "project", "grant", "task", "out", "contact"),
                    "unknown record type")
            return db.get(args["kind"], args["id"])
        if action == "history":
            project, grant = args["project"], args.get("grant")
            result = {}
            for kind in ("task", "out", "mail"):
                rows = db.rows(kind, project)
                if grant:
                    rows = [r for r in rows if grant in r.get("grants", [r.get("grant")])]
                result[kind] = [{k: row[k] for k in ("id", "grant", "state", "title", "task",
                                "intent", "version", "batch", "total", "sent_at", "updated",
                                "kind", "time", "gmail_id") if k in row} for row in rows]
            return result
        require(action in ACTIONS, "unsupported action")
        return getattr(db, action)(**args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--home", help="Absolute private state directory outside the skill installation")
    parser.add_argument("action", choices=(*ACTIONS, "schema"))
    parser.add_argument("input", nargs="?", default="{}", help="JSON, @file, b64:... or - for stdin")
    args = parser.parse_args()
    if args.action == "schema":
        return dict(version=VERSION, settings=DEFAULTS, shortcuts=COMMANDS,
                    actions={k: str(inspect.signature(getattr(Pilot, k))) for k in ACTIONS
                             if hasattr(Pilot, k)}, show="kind,id", history="project,grant?")
    raw = args.input
    if raw == "-":
        raw = sys.stdin.buffer.read()
    elif raw.startswith("@"):
        raw = Path(raw[1:]).read_bytes()
    elif raw.startswith("b64:"):
        raw = base64.b64decode(raw[4:], validate=True)
    data = json.loads(raw)
    db = Pilot(args.home)
    try:
        return execute(db, args.action, data)
    finally:
        db.con.close()


if __name__ == "__main__":
    if os.name != "nt":
        os.umask(0o077)
    try:
        result = main()
        sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8"))
    except (ValueError, TypeError, OSError, KeyError, sqlite3.Error, zipfile.BadZipFile) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
