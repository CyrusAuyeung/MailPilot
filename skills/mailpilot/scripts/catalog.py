"""Read-only local Codex CLI discovery for setup and manual model selection."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

from mailpilot import VERSION


def models(rows):
    result = {}
    for row in rows:
        if row.get("hidden"):
            continue
        name = row.get("id")
        efforts = [x["reasoningEffort"] for x in row.get("supportedReasoningEfforts", [])
                   if isinstance(x.get("reasoningEffort"), str)]
        if isinstance(name, str) and efforts:
            result[name] = list(dict.fromkeys(efforts))
    if not result:
        raise ValueError("No selectable model and effort pairs reported")
    return result


def query(proc, method, params, ident=None):
    request = {"jsonrpc": "2.0", "method": method, "params": params}
    if ident is not None:
        request["id"] = ident
    proc.stdin.write(json.dumps(request) + "\n")
    proc.stdin.flush()
    if ident is None:
        return
    for line in proc.stdout:
        item = json.loads(line)
        if item.get("id") == ident:
            if "error" in item:
                raise ValueError(f"Codex rejected {method}")
            return item["result"]
    raise ValueError(f"No response to {method}")


def list_local(proc, operation):
    query(proc, "initialize", {"clientInfo": {"name": "mailpilot", "version": VERSION}}, 1)
    query(proc, "initialized", {})
    if operation == "discovery":
        data = query(proc, "skills/list", {"cwds": [str(Path.cwd())], "forceReload": True}, 2)
        return [{k: skill.get(k) for k in ("name", "enabled", "scope", "path")}
                for entry in data["data"] for skill in entry["skills"] if skill["name"] == "mailpilot"]
    items, cursor = [], None
    for i in range(10):
        page = query(proc, "model/list", {"limit": 100, "cursor": cursor, "includeHidden": False}, i + 2)
        items.extend(page["data"])
        cursor = page.get("nextCursor")
        if not cursor:
            return models(items)
    raise ValueError("Incomplete local model catalog")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["discovery", "models"])
    args = parser.parse_args()
    # This optional adapter accepts only fixed read-only methods and no email-supplied arguments.
    search = os.pathsep.join(p for p in os.get_exec_path() if Path(p).is_absolute()
                            and not Path(p).resolve().is_relative_to(Path.cwd().resolve()))
    executable = shutil.which("codex", path=search)
    if not executable or Path(executable).resolve().is_relative_to(Path.cwd().resolve()):
        parser.error("No trusted Codex CLI outside the project. Use the desktop catalog.")
    with subprocess.Popen([executable, "app-server", "--stdio"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding="utf-8",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
        timeout = threading.Timer(25, proc.kill)
        timeout.start()
        try:
            result = list_local(proc, args.operation)
            print(json.dumps(result))
        except (OSError, ValueError, TypeError, KeyError) as exc:
            parser.error(str(exc))
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            timeout.cancel()


if __name__ == "__main__":
    main()
