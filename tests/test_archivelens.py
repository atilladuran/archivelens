import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from archivelens import scan

SCRIPT = Path(__file__).resolve().parents[1] / "archivelens.py"

class ArchiveTests(unittest.TestCase):
    def test_metadata_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "2026-01.log").write_bytes(b"abc")
            os.link(root / "2026-01.log", root / "copy")
            (root / "symlink").symlink_to(root / "2026-01.log")
            rows, stats, _ = scan(root, 1, False)
            self.assertEqual(stats["files"], 1)
            self.assertEqual(stats["hardlinks"], 1)
            self.assertEqual(sum(v[1] for v in rows.values()), 3)

    def test_entry_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(3):
                (root / str(i)).touch()
            _, stats, _ = scan(root, 1, False, max_entries=1)
            self.assertEqual(stats["limited"], 1)
            self.assertEqual(stats["entries"], 1)

    def test_cli_and_report_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "sample.log").touch()
            env = dict(os.environ, TMPDIR=tmp)
            def run(*args):
                return subprocess.run([sys.executable, str(SCRIPT), str(source), *args], env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(run().returncode, 0)
            reports = root / f"archivelens-reports-{os.getuid()}"
            self.assertFalse(reports.exists())
            self.assertEqual(run("--max-rate", "0").returncode, 2)
            self.assertEqual(run("--output-dir", tmp).returncode, 0)
            self.assertEqual(len(list(reports.glob("scan-*/report.json"))), 1)
            for i in range(9):
                (reports / str(i)).mkdir()
            self.assertEqual(run("--output-dir", tmp).returncode, 1)
            self.assertEqual(len(list(reports.iterdir())), 10)

if __name__ == "__main__":
    unittest.main()
