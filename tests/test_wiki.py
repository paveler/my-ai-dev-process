"""The example wiki must work independently of the code repository."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/project-wiki"


class Wiki(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = shutil.copytree(EXAMPLE, Path(folder.name) / "project-wiki")

    def check(self, status=1):
        p = subprocess.run([sys.executable, "-I", "tools/check_wiki.py"], cwd=self.root,
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, status, p.stderr)
        return p.stderr

    def test_standalone(self):
        self.check(0)

    def test_missing_owner_and_index_entry(self):
        page = self.root / "wiki/questions/another.md"
        page.write_text("---\ntitle: Who decides?\ntype: question\nstatus: open\n"
                        "updated: 2026-12-26\n---\n", encoding="utf-8")
        errors = self.check()
        self.assertIn("owner", errors)
        self.assertIn("wiki/index.md", errors)

    def test_sources_and_links(self):
        with next((self.root / "raw/briefs").glob("*.md")).open("a") as f:
            f.write("changed")
        (self.root / "raw/new.md").touch()
        (self.root / "wiki/spec/pricing.md").unlink()
        errors = self.check()
        self.assertIn("SHA-256", errors)
        self.assertIn("no entry", errors)
        self.assertIn("check the link", errors)
