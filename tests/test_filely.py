import json
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from urllib.request import Request, urlopen

import organizer.history as history_mod
import organizer.settings as settings_mod
from organizer.archive_inspector import extract_zip_safely, inspect_zip
from organizer.categorizer import get_category, get_extension
from organizer.duplicates import find_duplicates, remove_duplicates
from organizer.mover import build_unique_path, move_file
from organizer.scanner import scan_folder
from organizer.stats import compute_storage_stats
from web.server import create_server


class FilelyCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data_dir = self.root / "_state"
        self.settings_file = self.data_dir / "settings.json"
        self.history_file = self.data_dir / "history.json"
        self.p1 = mock.patch.object(settings_mod, "DATA_DIR", self.data_dir)
        self.p2 = mock.patch.object(settings_mod, "SETTINGS_FILE", self.settings_file)
        self.p3 = mock.patch.object(history_mod, "DATA_DIR", self.data_dir)
        self.p4 = mock.patch.object(history_mod, "HISTORY_FILE", self.history_file)
        for p in (self.p1, self.p2, self.p3, self.p4):
            p.start()

    def tearDown(self):
        for p in (self.p1, self.p2, self.p3, self.p4):
            p.stop()
        self.tmp.cleanup()

    def test_compound_extension_and_category(self):
        self.assertEqual(get_extension(Path("backup.tar.gz")), ".tar.gz")
        self.assertEqual(get_category(Path("backup.tar.gz")), "Archives")
        self.assertEqual(get_category(Path("script.PY")), "Code")
        self.assertEqual(get_category(Path("README")), "Others")

    def test_move_conflict_policies(self):
        src1 = self.root / "report.pdf"
        src1.write_text("first", encoding="utf-8")
        dest = self.root / "Documents"
        r1 = move_file(src1, dest, conflict_policy="rename")
        self.assertEqual(r1["status"], "moved")

        src2 = self.root / "report.pdf"
        src2.write_text("second", encoding="utf-8")
        r2 = move_file(src2, dest, conflict_policy="rename")
        self.assertEqual(r2["status"], "moved")
        self.assertTrue(r2["destination"].endswith("report (1).pdf"))

        src3 = self.root / "report.pdf"
        src3.write_text("third", encoding="utf-8")
        r3 = move_file(src3, dest, conflict_policy="skip")
        self.assertEqual(r3["status"], "skipped")
        self.assertTrue(src3.exists())

    def test_scan_ignores_partial_and_metadata(self):
        (self.root / "photo.png").write_bytes(b"png")
        (self.root / "video.mp4.crdownload").write_bytes(b"partial")
        (self.root / "desktop.ini").write_text("meta", encoding="utf-8")
        scan = scan_folder(self.root)
        self.assertEqual(scan["count"], 1)
        self.assertEqual(scan["files"][0]["name"], "photo.png")

    def test_duplicates_detect_and_trash(self):
        f1 = self.root / "a.txt"
        f2 = self.root / "Documents" / "a_copy.txt"
        f2.parent.mkdir(parents=True, exist_ok=True)
        f1.write_text("identical content 12345", encoding="utf-8")
        f2.write_text("identical content 12345", encoding="utf-8")

        dupes = find_duplicates(self.root, include_subfolders=True)
        self.assertEqual(dupes["group_count"], 1)
        # Prefers keeping the organized subfolder copy
        keep_copy = [c for c in dupes["groups"][0]["copies"] if c["recommended_keep"]][0]
        self.assertIn("Documents", keep_copy["relative_path"])

        remove_res = remove_duplicates(self.root, [str(f1)], mode="trash")
        self.assertEqual(remove_res["removed_count"], 1)
        self.assertFalse(f1.exists())
        self.assertTrue(f2.exists())

    def test_zip_inspect_and_safe_extract(self):
        zip_path = self.root / "sample.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("hello.txt", "hello world")

        info = inspect_zip(zip_path, self.root)
        self.assertEqual(info["status"], "ok")
        self.assertEqual(info["file_count"], 1)

        ext_res = extract_zip_safely(zip_path, self.root)
        self.assertEqual(ext_res["status"], "ok")
        self.assertTrue((Path(ext_res["extracted_to"]) / "hello.txt").exists())

    def test_storage_stats(self):
        (self.root / "img.jpg").write_bytes(b"a" * 100)
        doc_dir = self.root / "Documents"
        doc_dir.mkdir()
        (doc_dir / "doc.pdf").write_bytes(b"b" * 200)
        stats = compute_storage_stats(self.root)
        self.assertEqual(stats["total_files"], 2)
        self.assertEqual(stats["organized_files"], 1)
        self.assertEqual(stats["unsorted_files"], 1)
        self.assertEqual(stats["total_size_bytes"], 300)

    def test_api_end_to_end(self):
        target = self.root / "downloads"
        target.mkdir()
        (target / "script.py").write_text("print('hi')", encoding="utf-8")
        (target / "script_copy.py").write_text("print('hi')", encoding="utf-8")
        (target / "bundle.tar.gz").write_bytes(b"archive-bytes")
        with zipfile.ZipFile(target / "pack.zip", "w") as zf:
            zf.writestr("inside.txt", "abc")

        server = create_server(port=0, folder_override=target)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"

        def get_json(path):
            with urlopen(f"{base}{path}") as resp:
                return json.loads(resp.read().decode("utf-8"))

        def post_json(path, payload):
            req = Request(
                f"{base}{path}",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req) as resp:
                return json.loads(resp.read().decode("utf-8"))

        try:
            # HTML loads
            with urlopen(f"{base}/") as resp:
                html = resp.read().decode("utf-8")
                self.assertIn("Filely", html)
                self.assertIn("Scan &amp; Organize", html)

            # Overview & Scan
            overview = get_json("/api/overview")
            self.assertEqual(overview["stats"]["unsorted_files"], 4)
            self.assertEqual(overview["duplicates_summary"]["group_count"], 1)

            scan = get_json("/api/scan")
            self.assertEqual(scan["count"], 4)

            # Organize all
            org = post_json("/api/organize", {})
            self.assertEqual(org["moved"], 4)
            self.assertIsNotNone(org["run_number"])

            # Verify moved into correct subfolders
            self.assertTrue((target / "Code" / "script.py").exists())
            self.assertTrue((target / "Archives" / "bundle.tar.gz").exists())
            self.assertTrue((target / "Archives" / "pack.zip").exists())

            # Inspect ZIP inside Archives
            zip_info = post_json("/api/zip/inspect", {"path": str(target / "Archives" / "pack.zip")})
            self.assertEqual(zip_info["file_count"], 1)

            # History & restore run
            hist = get_json("/api/history")
            self.assertEqual(hist["total_runs"], 1)
            restore = post_json("/api/history/restore-run", {"run_number": org["run_number"]})
            self.assertEqual(restore["restored"], 4)
            self.assertTrue((target / "script.py").exists())
            self.assertTrue((target / "bundle.tar.gz").exists())
        finally:
            server.filely_app.watcher.stop()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
