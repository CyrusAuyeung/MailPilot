"""Exercise two identities, an unrelated checkout and a separate skill directory."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mailpilot" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import delivery
from mailpilot import execute
from outbox import Pilot


class Isolation(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "test project"
        self.project.mkdir()

    def call(self, *args, home=None, success=True):
        env = dict(os.environ, CODEX_HOME=str(home or self.root / "Test Home"))
        command = [sys.executable, "-B", str(SCRIPTS / "mailpilot.py"), *map(str, args)]
        result = subprocess.run(command, cwd=self.project, env=env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return json.loads(result.stdout if success else result.stderr)

    def pilot(self, name):
        pilot = Pilot(self.root / name)
        self.addCleanup(pilot.con.close)
        return pilot

    def test_relative_or_installation_state_fails_before_writing(self):
        self.assertIn("absolute", self.call("dashboard", home="local", success=False)["error"])
        self.assertIn("absolute", self.call("--home", "relative", "dashboard", success=False)["error"])
        self.assertIn("absolute", self.call("--home", "", "dashboard", success=False)["error"])
        bad = self.project / "skills" / "mailpilot" / "state"
        self.assertIn("installation", self.call("--home", bad, "dashboard", success=False)["error"])
        self.assertEqual(list(self.project.iterdir()), [])

    def test_default_and_explicit_state_do_not_overlap(self):
        custom = self.root / "独立状态"
        primary = "first@example.org"
        settings = json.dumps({"mailbox": primary, "owners": [primary]})
        self.call("setup", settings)
        self.assertEqual(self.call("--home", custom, "dashboard"), [])
        self.assertIn("unknown", self.call("--home", custom, "profile", success=False)["error"])
        self.assertEqual(self.call("profile")["mailbox"], primary)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_pre_project_change_cannot_inherit_routes_or_contacts(self):
        a, b = "a@example.org", "b@example.org"
        first = self.pilot("first")
        execute(first, "setup", dict(mailbox=a, owners=[a], settings={
            "drive": True, "group": True, "thread_mode": "sender", "device": "personal"}))
        execute(first, "contact", dict(name="Lin", email="guest@example.org"))
        with self.assertRaisesRegex(ValueError, "separate state"):
            execute(first, "setup", dict(mailbox=b, owners=[b]))
        with self.assertRaisesRegex(ValueError, "separate state"):
            execute(first, "begin_verify", dict(mailbox=b, profile_email=b, email="owner@example.net",
                    sending=[dict(is_primary=True, send_as_email=b)]))
        self.assertEqual(execute(first, "profile", {})["mailbox"], a)
        second = self.pilot("second")
        profile = execute(second, "setup", dict(mailbox=b, owners=[b]))
        self.assertFalse(profile["cfg"]["drive"] or profile["cfg"]["group"])
        self.assertEqual(profile["cfg"]["thread_mode"], "invitation")
        self.assertNotEqual(profile["cfg"]["device"], "personal")
        with self.assertRaises(ValueError):
            execute(second, "resolve", {"who": "Lin"})

    def test_verification_before_setup_selects_a_single_mailbox(self):
        pilot = self.pilot("personal")
        mailbox = "pilot@example.org"
        execute(pilot, "begin_verify", dict(mailbox=mailbox, profile_email=mailbox,
                email="me@example.net", sending=[dict(is_primary=True, send_as_email=mailbox)]))
        with self.assertRaisesRegex(ValueError, "separate state"):
            execute(pilot, "setup", dict(mailbox="b@example.org", owners=["b@example.org"]))
        execute(pilot, "setup", dict(mailbox=mailbox, owners=[mailbox]))

    def test_refuses_redirected_state_and_linked_database(self):
        linked = self.root / "link"
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(self.project), str(linked))
        else:
            linked.symlink_to(self.project, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.pilot(linked / "state")
        self.assertEqual(list(self.project.iterdir()), [])
        private = self.root / "existing"
        private.write_bytes(b"keep")
        os.link(private, self.project / "state.sqlite3")
        with self.assertRaises(ValueError):
            self.pilot(self.project)
        self.assertEqual(private.read_bytes(), b"keep")

    def test_renamed_ledger_is_not_an_attachment(self):
        self.pilot("state")
        shutil.copyfile(self.root / "state" / "state.sqlite3", self.project / "summary.txt")
        with self.assertRaisesRegex(ValueError, "database"):
            delivery.snapshot(self.project, ["summary.txt"])

    def test_cache_does_not_overwrite_existing_rules(self):
        folder = self.project / ".codex-mail"
        folder.mkdir()
        rule = folder / ".gitignore"
        rule.write_bytes(b"# Existing rule\n*\n")
        (self.project / "report.txt").write_bytes(b"ok")
        delivery.snapshot(self.project, ["report.txt"])
        self.assertEqual(rule.read_bytes(), b"# Existing rule\n*\n")
        self.assertFalse((self.project / ".gitignore").exists())

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_clean_repository_excludes_local_snapshots_by_default(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.project, timeout=20)
        git("init", "-q")
        (self.project / "report.txt").write_bytes(b"ok")
        delivery.snapshot(self.project, ["report.txt"])
        self.assertEqual(git("ls-files", "--others", "--exclude-standard").splitlines(),
                         [b"report.txt"])
