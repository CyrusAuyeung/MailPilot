import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/mailpilot/scripts"
sys.path.insert(0, str(SCRIPTS))
import delivery as d


class Templates(unittest.TestCase):
    def test_question_escapes_and_keeps_subject(self):
        data = dict(kind="question", lang="zh-CN", project="折 <纸>", task="MP-4",
                    model="M", effort="high", subject="Re: 折纸", body="第一行\n第二行",
                    options=["<img 'src=x'>", "A&B"], device="设备-1")
        msg = d.render(data)
        self.assertEqual(msg["subject"], data["subject"])
        self.assertIn("A. <img", msg["text"])
        self.assertIn("A&amp;B", msg["html"])
        self.assertIn("第一行<br>第二行", msg["html"])
        self.assertNotIn("<img", msg["html"])
        for part in (msg["html"], msg["text"]):
            self.assertIn("high", part)
            self.assertIn("设备-1", part)
            self.assertIn("MailPilot · Codex", part)

    def test_real_cli_and_compact(self):
        data = {"kind": "ack", "project": "Garden", "body": "Received"}
        response = subprocess.run([sys.executable, "-B", str(SCRIPTS / "delivery.py"),
                                   "render", "-"], input=json.dumps(data).encode(),
                                  capture_output=True, check=True)
        self.assertEqual(json.loads(response.stdout), d.render(data))
        self.assertIn("Unverified", d.render(data)["text"])

    def test_localized_delivery(self):
        msg = d.render(dict(kind="delivery", project="鳥", lang="ja",
                            labels=dict(delivery="納品", model="モデル", effort="推論",
                                        unknown="未確認", hint="返信してください", files="添付"),
                            files=[{"name": "鳥.pdf", "size": 814}]))
        self.assertIn("添付", msg["text"])
        self.assertIn("鳥.pdf", msg["html"])
        self.assertNotIn("Unverified", msg["text"])

    def test_reject_malformed_inputs(self):
        for invalid in [
            {"subject": "OK\r\nBcc: outsider@example.com"},
            {"files": [{"name": "D:/Private/file.zip", "size": 1}]},
            {"links": [{"url": "https://drive.google.com@example.org/a", "name": "link"}]},
            {"links": [{"url": "javascript:alert(1)", "name": "link"}]},
            {"lang": 'zh" data-a="bad'},
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                d.render({"project": "P", **invalid})


class Snapshots(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.files = ["first.pdf", "second.wav", "节目单.pdf"]
        for index, filename in enumerate(self.files):
            (self.root / filename).write_bytes(bytes([index]) * 250)

    def test_batches_snapshot_history_restore(self):
        result = d.snapshot(self.root, self.files, limit=520)
        self.assertEqual([len(batch) for batch in result["emails"]], [2, 1])
        self.assertEqual(result["drive"], [])
        version = result["version"]
        self.assertEqual(result, d.verify(self.root, version))
        (self.root / self.files[0]).write_bytes(b"new bytes")
        restored = d.restore(self.root, version, "history/v1")
        self.assertEqual(restored[0]["sha256"], result["files"][0]["sha256"])
        self.assertNotEqual(d.sha256_file(self.root / self.files[0]), restored[0]["sha256"])
        with self.assertRaises(FileExistsError):
            d.restore(self.root, version, "history/v1")

    def test_drive_is_opt_in_and_only_for_oversize_files(self):
        (self.root / "tiny.pdf").write_bytes(b"tiny")
        export = d.snapshot(self.root, ["tiny.pdf", "first.pdf"], limit=10, drive=True)
        self.assertEqual(export["drive"], [export["files"][1]])
        self.assertEqual(export["emails"], [[export["files"][0]]])

    def test_automatic_volumes_roundtrip_and_invalid_sets(self):
        original = os.urandom(2000)
        (self.root / "录音.wav").write_bytes(original)
        version = d.snapshot(self.root, ["录音.wav"], limit=320)["version"]
        result = d.verify(self.root, version)
        paths = [self.root / e["path"] for message in result["emails"] for e in message]
        self.assertGreater(len(paths), 1)
        self.assertTrue(all(p.stat().st_size <= 320 for p in paths))
        checksum = result["files"][0]["sha256"]
        dest = self.root / "joined"
        for parts, digest in [(paths[1:], checksum), (paths * 2, checksum), (paths, "a" * 64)]:
            with self.assertRaises(ValueError):
                d.join(parts, dest, digest, len(original))
            self.assertFalse(dest.exists())
        d.join(paths[::-1], dest, checksum, len(original))
        self.assertEqual((dest / "录音.wav").read_bytes(), original)

    def test_snapshot_verification_detects_edits_and_manifest_escape(self):
        export = d.snapshot(self.root, self.files)
        path = self.root / export["files"][0]["path"]
        path.write_bytes(b"wrong")
        with self.assertRaises(ValueError):
            d.verify(self.root, export["version"])
        export = d.snapshot(self.root, self.files)
        path = self.root / export["files"][0]["path"]
        export["files"][0]["path"] = "../../private.pdf"
        (path.parents[1] / "manifest.json").write_text(json.dumps(export), encoding="utf-8")
        with self.assertRaises(ValueError):
            d.verify(self.root, export["version"])

    def test_entire_batch_must_belong_to_one_manifest(self):
        export = d.snapshot(self.root, self.files, limit=300)
        self.write_manifest({**export, "files": export["files"][:1]})
        self.write_manifest({**export, "emails": export["emails"][1:]})
        self.write_manifest({**export, "drive": [export["files"][0]]})
        export = d.snapshot(self.root, ["first.pdf"], limit=50)
        self.write_manifest({**export, "emails": export["emails"][:-1]})

    def write_manifest(self, corrupted):
        folder = self.root / ".codex-mail" / "deliveries" / corrupted["version"]
        (folder / "manifest.json").write_text(json.dumps(corrupted), encoding="utf-8")
        with self.assertRaises(ValueError):
            d.verify(self.root, corrupted["version"])

    def test_private_paths(self):
        for name in ["../other.txt", ".codex-mail/state.sqlite3", ".git/config", ".env",
                     "auth.json", "credentials.json", "invoice.exe.pdf", "private_key.pem",
                     "Report.pdf:meta", "report.zip.001/../test"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                d.inspect_file(self.root, name)

    def test_links(self):
        hard = self.root / "copy.txt"
        os.link(self.root / self.files[0], hard)
        with self.assertRaises(ValueError):
            d.snapshot(self.root, ["copy.txt"])
        try:
            (self.root / "link").symlink_to(self.root, target_is_directory=True)
        except OSError:
            return  # Symlink creation requires a separate privilege on some Windows hosts.
        with self.assertRaises(ValueError):
            d.inspect_file(self.root, "link/second.wav")

    def test_filtered_zip(self):
        name = "deliverables.zip"
        for member in ("./secret.txt", "../file.png", "assets/token.json",
                       ".codex-mail/state.sqlite", "setup.bat", "docs/more.zip"):
            with zipfile.ZipFile(self.root / name, "w") as z:
                z.writestr(member, b"hidden")
            with self.subTest(member=member), self.assertRaises(ValueError):
                d.snapshot(self.root, [name])
        with zipfile.ZipFile(self.root / name, "w") as z:
            z.writestr("docs/board.pdf", b"sample")
        self.assertEqual(d.inspect_file(self.root, name)["name"], name)


if __name__ == "__main__":
    unittest.main()
