"""Integration tests with synthetic repositories and a local CLI stub."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Tools(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        self.env.update(HOME=state.name, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                        GIT_AUTHOR_EMAIL="a@example.invalid", GIT_COMMITTER_EMAIL="a@example.invalid")
        self.call("git", "init", "-qb", "main")
        self.write("a.md", "old\n\n")
        self.commit()
        self.call("git", "switch", "-qc", "proposal")

    def call(self, *args, code=0):
        p = subprocess.run(args, capture_output=True, text=True, env=self.env, cwd=self.repo)
        self.assertEqual(p.returncode, code, p.stderr + p.stdout)
        return p.stdout + p.stderr

    def script(self, name, *args, **kw):
        return self.call(sys.executable, "-I", ROOT / name, *args, **kw)

    def write(self, path, text):
        target = self.repo / path
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(text, encoding="utf-8")
        return target

    def commit(self, message="test", code=0):
        self.call("git", "add", ".")
        return self.call("git", "commit", "-qm", message, code=code)

    def test_public_boundary(self):
        shutil.copytree(ROOT / "harness", self.repo / "harness")
        shutil.copy(ROOT / "harness/hooks/commit-msg", self.repo / ".git/hooks/commit-msg")
        self.write(".git/private-terms", "internal-name\n")
        self.write("a.md", "INTERNAL-NAME")
        self.write("new.md", "public")
        self.call("git", "add", "a.md")
        self.write("a.md", "clean")
        out = self.call("git", "commit", "-qm", "ok", code=1)
        self.assertIn("diff", out)
        self.assertNotIn("internal-name", out.lower())
        self.assertIn("message", self.commit("Internal-Name", code=1))
        self.commit()
        self.write("internal-name.md", "public")
        self.assertIn("path", self.commit(code=1))

    def test_review(self):
        self.write("a.md", "expected-text")
        self.write("b.md", "other-text")
        self.commit()
        args = ("harness/run.py", "review", "main", "--spec", "--path", "a.md")
        out = self.script(*args)
        self.assertIn("Review the specification", out)
        self.assertNotIn("other-text", out)
        self.assertIn("counterexample", self.script(*args[:3], "--challenge"))
        self.env["PATH"] = str(self.repo) + os.pathsep + self.env["PATH"]
        fake = self.write("kimi", """#!/usr/bin/env python3
from pathlib import Path
import json,sys
profile = Path(sys.argv[sys.argv.index('--agent-file')+1]).read_text()
assert 'tools: [Read, Glob, Grep]' in profile
text = Path('review.txt').read_text()
assert 'expected-text' in text and 'other-text' not in text
print(json.dumps(dict(role="assistant",content="received")))
""")
        fake.chmod(0o700)
        self.assertEqual(self.script(*args, "--kimi"), "received\n")
        self.write("kimi", "#!/bin/sh\nexit 0\n")
        self.assertIn("returned no report", self.script(*args, "--kimi", code=1))
        self.write("kimi", "#!/bin/sh\nexit 3\n")
        self.assertIn("code 3", self.script(*args, "--kimi", code=1))

    def test_failed_turn_cannot_look_clean(self):
        self.write("a.md", "new")
        self.commit()
        self.env["PATH"] = str(self.repo) + os.pathsep + self.env["PATH"]
        cli = self.write("kimi", """#!/bin/sh
echo '{"role":"assistant","content":"No findings."}'
echo '{"type":"turn.ended","error":{"message":"quota exhausted"}}'
""")
        cli.chmod(0o700)
        self.script("harness/run.py", "review", "main", "--kimi", code=1)
        record, = Path(self.env["HOME"]).rglob("*.json")
        self.assertEqual(json.loads(record.read_text())["reason"], "quota")

    def test_wiki_code(self):
        folder = self.repo / "copy"
        shutil.copytree(ROOT / "examples/project-wiki", folder)
        page = folder / "wiki/facts/pricing.md"
        text = page.read_text().split("Code:")[0]
        rev = self.call("git", "rev-parse", "HEAD").strip()
        self.write("a.md", "\nnew")
        for ref, status in [(f"a.md:1@{rev}", 0), (f"a.md:2@{rev}", 1),
                            (f"other.md:1@{rev}", 1), ("a.md:1@0000000", 1)]:
            page.write_text(text + "Code: demo/" + ref + "\n")
            self.script(folder / "tools/check_wiki.py", "--repo", "demo=.", code=status)

    def test_scale(self):
        self.write("wiki/questions/0001-one.md", "---\nstatus: closed\n---\n")
        self.write("wiki/decisions/0001-change.md", "fact")
        self.commit()
        self.write("history", "## 2026-12-01 Test (base) — OK\n## 2026-12-02 T — LIMIT, time\n")
        stats = json.loads(self.script("tools/scale.py", "--wiki", ".", "HEAD", "--history", "history"))
        self.assertEqual(stats["commits"], 2)
        self.assertEqual(stats["closed"], 1)
        self.assertEqual(stats["decisions"], 1)
        self.assertEqual(stats["review"], {"OK": 1, "LIMIT": 1})

    def test_migration(self):
        path = "examples/migration/compare.py"
        bad = self.script(path, "--broken", code=1)
        self.assertIn("3000 mismatch in state", bad)
        self.assertEqual(self.script(path).count("response and state match"), 4)

    def test_eval(self):
        path = "examples/eval/score.py"
        sample = ROOT / "examples/eval/sample.csv"
        self.assertIn("exact answers 2/2", self.script(path, sample))
        partial = self.write("incomplete.csv", "\n".join(sample.read_text().splitlines()[:2]))
        self.assertIn("complete A/B pairs", self.script(path, partial, code=1))
