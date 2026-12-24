"""Regression checks for the public release boundary. No real mail or credentials."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import package


class Release(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_only_reviewed_files_are_read(self):
        for name in package.PUBLIC_FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((package.ROOT / name).read_bytes())
        for name in ("docs/personal.md", "tests/test_real_mail.py", ".codex-mail/inbox/message",
                     "skills/mailpilot/scripts/private.py", "test-run/notes.txt",
                     ".github/modernize/.runtime/notes", "dist/history.zip", "state.sqlite3"):
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"\0private data")
        data = package.collect(self.root)
        self.assertEqual(set(data), package.PUBLIC_FILES)
        self.assertEqual(data, package.collect(package.ROOT))
        (self.root / "docs/usage.md").unlink()
        with self.assertRaises(FileNotFoundError):
            package.collect(self.root)

    def test_reject_private_content_without_echoing_it(self):
        for sample in ("person@" + "mailbox" + ".com", "C:\\" + "Users\\TestUser\\desktop",
                       "/home" + "/testuser/mail", "ghp_" + "A" * 30, "sk-" + "B" * 40,
                       "-----BEGIN " + "PRIVATE KEY-----", "refresh_token" + "=" + repr("X" * 12),
                       "-".join("1" * n for n in (8, 4, 4, 4, 12)), "9" * 16, "MP-" + "a" * 12):
            with self.subTest(kind=sample[:3]), self.assertRaises(ValueError) as error:
                package.screen("example.md", sample.encode("utf-8"))
            self.assertNotIn(sample, str(error.exception))
        package.screen("example.md", b"test+project@example.org")

    def test_archive_reproducible_and_paths_portable(self):
        files = package.collect(package.ROOT)
        data = package.archive_bytes(files)
        self.assertEqual(data, package.archive_bytes(dict(reversed(list(files.items())))))
        with ZipFile(io.BytesIO(data)) as z:
            expected = [f"{package.NAME}/{name}" for name in sorted(files)]
            self.assertEqual(z.namelist(), expected)
            for name in expected:
                self.assertNotIn("..", name.split("/"))
                self.assertEqual(z.read(name), files[name.split("/", 1)[1]])

    def test_corruption_and_replaced_pair_fail_verification(self):
        data = package.archive_bytes({"LICENSE": b"ok"})
        arc = self.root / package.ARCHIVE
        digest = self.root / package.CHECKSUM
        arc.write_bytes(data)
        digest.write_bytes(package.checksum(data))
        package.check_pair(self.root, data)
        changed = data + b"x"
        arc.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "checksum"):
            package.check_pair(self.root, data)
        digest.write_bytes(package.checksum(changed))
        with self.assertRaisesRegex(ValueError, "sources"):
            package.check_pair(self.root, data)

    def test_links_and_heading_targets(self):
        readme = self.root / "README.md"
        readme.write_text("# First steps\n[Start](#first-steps)", encoding="utf-8")
        package.check_links(self.root)
        for link in ("../outside.md", "missing.md", "#gone"):
            readme.write_text(f"[More]({link})", encoding="utf-8")
            with self.assertRaises(ValueError):
                package.check_links(self.root)
