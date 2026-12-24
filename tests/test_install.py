"""Offline tests using an isolated Codex home and a fixture skill."""

from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import install


class InstallerTest(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name).resolve()
        self.home = self.root / "test codex home"
        self.dest = self.home / "skills" / "mailpilot"
        self.source = self.root / "fixture" / "skills" / "mailpilot"
        for name in install.SKILL_FILES:
            file = self.source / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes((install.SOURCE / name).read_bytes())
        self.script = self.source / "scripts" / "catalog.py"
        self.script.write_text("v = 1\n")
        for ctx in (
            patch.dict(os.environ, {"CODEX_HOME": str(self.home)}),
            patch.object(install, "SOURCE", self.source),
            redirect_stdout(io.StringIO()),
        ):
            ctx.__enter__()
            self.addCleanup(ctx.__exit__, None, None, None)

    def test_file_hashes_and_cached_code(self):
        cache = self.source / "scripts" / "__pycache__"
        cache.mkdir()
        (cache / "cached.pyc").write_bytes(b"test")
        install.run("install")
        self.assertFalse((self.dest / "scripts" / "__pycache__").exists())
        install.run("install")
        install.run("doctor")
        self.assertEqual((self.dest / "LICENSE").read_bytes(), (self.source / "LICENSE").read_bytes())
        cache2 = self.dest / "scripts" / "__pycache__"
        cache2.mkdir()
        (cache2 / "cached.pyc").write_bytes(b"test")
        install.run("doctor")

    def test_upgrade_rollback_and_uninstall_preserve_state(self):
        state = self.home / "mailpilot" / "state.sqlite3"
        state.parent.mkdir(parents=True)
        state.write_bytes(b"private")
        install.run("install")
        script = self.dest / "scripts" / self.script.name
        self.script.write_text("v = 2\n")
        with self.assertRaisesRegex(ValueError, "update"):
            install.run("install")
        install.run("update")
        self.assertEqual(script.read_text(), "v = 2\n")
        install.run("rollback")
        self.assertEqual(script.read_text(), "v = 1\n")
        install.run("uninstall")
        self.assertFalse(self.dest.exists())
        self.assertEqual(state.read_bytes(), b"private")

    def test_does_not_replace_unrelated_skill_or_source(self):
        self.dest.mkdir(parents=True)
        note = self.dest / "SKILL.md"
        note.write_text("another skill")
        for action in ("install", "update", "uninstall", "rollback"):
            with self.assertRaisesRegex(ValueError, "Unmanaged"):
                install.run(action)
        self.assertEqual(note.read_text(), "another skill")
        with self.assertRaisesRegex(ValueError, "separate"):
            install.run("install", self.source)

    def test_untracked_and_modified_files_protected(self):
        install.run("install")
        note = self.dest / "templates" / "local.txt"
        note.write_text("owned by me")
        with self.assertRaisesRegex(ValueError, "Local changes"):
            install.run("uninstall")
        self.assertEqual(note.read_text(), "owned by me")
        note.unlink()
        script = self.dest / "scripts" / "mailpilot.py"
        script.write_text("v = 3\n")
        with self.assertRaisesRegex(ValueError, "Local changes"):
            install.run("update")
        self.assertEqual(script.read_text(), "v = 3\n")

    def test_failed_activation_rolls_back(self):
        install.run("install")
        self.script.write_text("v = 2\n")
        original = Path.rename

        def interrupt(source, dest):
            if source.name == "new":
                raise OSError("simulated failure")
            return original(source, dest)

        with patch.object(Path, "rename", interrupt), self.assertRaisesRegex(OSError, "simulated"):
            install.run("update")
        install.run("doctor")
        self.assertEqual((self.dest / "scripts" / self.script.name).read_text(), "v = 1\n")

    def test_damaged_source_never_replaces_installed_files(self):
        install.run("install")
        self.script.write_text("bad =\n")
        with self.assertRaises(SyntaxError):
            install.run("update")
        install.run("doctor")

    def test_source_inventory_excludes_private_and_missing_files(self):
        private = self.source / "references" / "private.json"
        private.write_text("private material")
        with self.assertRaisesRegex(ValueError, "Unexpected skill file"):
            install.run("install")
        self.assertFalse(self.dest.exists())
        private.unlink()
        install.run("install")
        removed = self.source / "templates" / "message.html"
        removed.unlink()
        with self.assertRaisesRegex(ValueError, "Missing skill files"):
            install.run("update")
        self.assertTrue((self.dest / "templates" / "message.html").is_file())
        install.run("doctor")

    def test_declines_state_and_project_cache_destinations(self):
        for dest in (self.home / "mailpilot", self.home / "mailpilot" / "backup" / "mailpilot",
                     self.root / "project" / ".codex-mail" / "mailpilot"):
            with self.subTest(target=dest), self.assertRaisesRegex(ValueError, "private"):
                install.run("install", dest)
            self.assertFalse(dest.exists())

    def test_doctor_uses_disposable_state_and_leaves_installation_intact(self):
        state = self.home / "mailpilot" / "state.sqlite3"
        state.parent.mkdir(parents=True)
        state.write_bytes(b"private")
        install.run("install")
        before = install.read_tree(self.dest)
        with patch.dict(os.environ, {"PYTHONPATH": str(self.root)}):
            (self.root / "sitecustomize.py").write_text("raise SystemExit(13)\n")
            install.run("doctor")
        self.assertEqual(state.read_bytes(), b"private")
        self.assertEqual(list(state.parent.iterdir()), [state])
        self.assertEqual(install.read_tree(self.dest), before)
        self.assertFalse((self.dest / "scripts" / "__pycache__").exists())

    def test_doctor_detects_mixed_cli_version_and_runtime_failure(self):
        with patch.object(install, "VERSION", "0.0.1"):
            install.run("install")
        with self.assertRaisesRegex(ValueError, "CLI version"):
            install.run("doctor")
        (self.source / "scripts" / "outbox.py").write_text("raise ImportError()\n")
        install.run("update")
        with self.assertRaisesRegex(ValueError, "Offline schema check failed"):
            install.run("doctor")
        self.assertFalse((self.home / "mailpilot").exists())

    def test_explicit_target(self):
        alt = self.root / "other" / "skills" / "mailpilot"
        install.run("install", alt)
        self.assertTrue((alt / "SKILL.md").is_file())
        self.assertFalse(self.home.exists())
        with self.assertRaisesRegex(ValueError, "named mailpilot"):
            install.run("install", self.root)

    def test_relative_codex_home_requires_explicit_destination(self):
        with patch.dict(os.environ, {"CODEX_HOME": "relative-profile"}):
            with self.assertRaisesRegex(ValueError, "absolute path"):
                install.target_path()
            self.assertEqual(install.target_path(self.dest), self.dest)

    def test_cli_round_trip_with_isolated_home(self):
        command = self.root / "fixture" / "install.py"
        command.write_bytes(Path(install.__file__).read_bytes())
        for action in ("install", "doctor", "update", "uninstall"):
            result = subprocess.run(
                [sys.executable, "-B", str(command), action],
                capture_output=True, timeout=20, env={**os.environ, "CODEX_HOME": str(self.home)},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.dest.is_dir(), action != "uninstall")

    def test_directory_links_are_rejected(self):
        area = self.root / "somewhere"
        area.mkdir()
        linked = self.root / "linked"
        def link(path):
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(area), str(path))
            else:
                path.symlink_to(area, target_is_directory=True)

        link(linked)
        with self.assertRaisesRegex(ValueError, "link"):
            install.run("install", linked / "mailpilot")
        self.assertEqual(list(area.iterdir()), [])
        link(self.source / "scripts" / "outside")
        with self.assertRaisesRegex(ValueError, "link"):
            install.run("install")
        self.assertFalse(self.dest.exists())

    def test_reparse_points_are_rejected(self):
        with patch.object(Path, "lstat") as info:
            info.return_value.st_mode = 0o040755
            info.return_value.st_file_attributes = 0x400
            with self.assertRaisesRegex(ValueError, "reparse point"):
                install.file_mode(self.dest)

    def test_invalid_rollback_paths_are_rejected(self):
        files = install.read_tree(self.source)
        for name in ("../secret", "scripts/../secret", "scripts/:secret", "scripts/a\\b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                install.validate({**files, name: b"data"})
