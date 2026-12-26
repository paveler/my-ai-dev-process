"""Проверяем команды как пользователь, на настоящих коммитах в отдельном Git."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Process(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.run_cmd("git", "init", "-q", "-b", "main")
        self.run_cmd("git", "config", "user.name", "Test")
        self.run_cmd("git", "config", "user.email", "test@example.invalid")
        self.write("AGENTS.md", "корень")
        self.write("tests/тариф 1.py", "def test_fee():\n    assert fee(3000) == 0\n")
        self.commit("исходное состояние")
        self.run_cmd("git", "switch", "-qc", "work")

    def write(self, name, value):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    def run_cmd(self, *args, status=0):
        p = subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True)
        self.assertEqual(p.returncode, status, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def commit(self, message):
        self.run_cmd("git", "add", ".")
        self.run_cmd("git", "commit", "-qm", message)

    def tool(self, *args, status=0):
        return self.run_cmd(sys.executable, "-I", ROOT / "harness/run.py", *args, status=status)

    def test_root_limit_in_bytes_and_index_isolation(self):
        self.write("AGENTS.md", "Ж" * 12288)
        self.commit("ровно 24 КиБ")
        self.write("AGENTS.md", "Ж" * 12289)
        self.run_cmd("git", "add", "AGENTS.md")
        self.write("AGENTS.md", "short")
        self.assertIn("24578", self.tool("budget", "--staged", status=1))
        self.assertIn("24576", self.tool("budget"))

    def test_nested_instructions_are_counted_by_path(self):
        for folder in ("one", "two"):
            self.write(folder + "/AGENTS.md", "a" * 30000)
        self.commit("два независимых каталога")
        self.tool("check", "main")
        self.write("one/nested/AGENTS.md", "b" * 2000)
        self.commit("слишком глубокая цепочка")
        self.assertIn("one/nested", self.tool("check", "main", status=1))

    def test_explanation_matches_exact_path_and_review_is_scoped(self):
        self.write("tests/тариф 1.py", "def test_fee():\n    assert fee(3000) == 300\n")
        self.write("app.py", "unrelated = 42")
        self.commit("новый тариф\n\nTest-change: тест.py — изменился тариф")
        self.assertIn("тариф 1.py", self.tool("check", "main", status=1))
        self.run_cmd("git", "commit", "--allow-empty", "-qm",
                     "условие\n\nTest-change: tests/тариф 1.py — платная доставка до 3100")
        self.tool("check", "main")
        review = self.tool("review", "main", "--tests")
        self.assertIn("платная доставка до 3100", review)
        self.assertNotIn("unrelated", review)
        self.assertIn("unrelated", self.tool("review", "main"))

    def test_deleted_and_skipped(self):
        (self.repo / "tests/тариф 1.py").unlink()
        samples = {"a.rs": "#[ignore]", "b.ts": "it.skip('name', run)",
                   "c.py": "@pytest.mark.xfail", "d.java": "@Disabled", "e.go": 't.Skip("later")'}
        for name, text in samples.items():
            self.write(name, text)
        self.commit("отключить")
        output = self.tool("check", "main", status=1)
        for path in ["тариф 1.py", *samples]:
            self.assertIn(path, output)

    def test_new_tests_pass_but_changed_multiline_assertions_need_review(self):
        self.write("sample.rs", "assert_eq!(\n    fee(3000),\n    0\n);\n")
        self.commit("новый тест")
        self.tool("check", "main")
        self.write("sample.rs", "assert_eq!(\n    fee(3000),\n    300\n);\n")
        self.commit("сменить ожидание")
        self.assertIn("sample.rs", self.tool("check", "HEAD~", status=1))

    def test_expected_value_far_from_assert(self):
        values = "".join(f"    {i},\n" for i in range(100))
        code = "assert_eq!(actual, vec![\n" + values + "]);\n"
        self.write("prices.rs", code)
        self.commit("проверка списка")
        self.write("prices.rs", code.replace("    91,", "    0,"))
        self.commit("сменить далёкое ожидание")
        self.assertIn("prices.rs", self.tool("check", "HEAD~", status=1))

    def test_unsupported_git_filename(self):
        # Работает и на файловых системах, где такое имя нельзя создать.
        self.write("source", "assert False")
        blob = self.run_cmd("git", "hash-object", "-w", "source").strip()
        raw_entry = b"100644 " + blob.encode() + b"\ttest_\xff.py\0"
        subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=self.repo,
                       input=raw_entry, env=self.env, check=True)
        self.run_cmd("git", "commit", "-qm", "добавить тест")
        self.assertIn("UTF-8", self.tool("budget", status=1))
        self.run_cmd("git", "read-tree", "main")
        self.run_cmd("git", "commit", "-qm", "удалить тест")
        self.assertIn("UTF-8", self.tool("check", "HEAD~", status=1))

    def test_repeat_review_and_clean_result(self):
        for n in range(1, 5):
            self.write("app.py", str(n))
            self.commit("правка")
            out = self.tool("round", "main", "open", "комментарий")
            self.assertEqual("сходимость" in out, n == 4)
            self.assertIn(f"раунд {n}", self.tool("round", "main", "open", "повтор"))
        self.tool("round", "main", "clean", "проверено")
        self.write("app.py", "5")
        self.commit("новая серия")
        self.assertIn("раунд 1", self.tool("round", "main", "open", "проверка"))

    def test_invalid_base_fails(self):
        self.tool("check", "missing", status=1)

    def test_adopt_kit_in_existing_project(self):
        for path in (ROOT / "harness").rglob("*"):
            if path.is_file() and path.suffix in {".md", ".py"}:
                self.write(path.relative_to(ROOT), path.read_text(encoding="utf-8"))
        self.commit("добавить комплект")
        self.tool("check", "main")

    def test_demo(self):
        output = self.run_cmd(sys.executable, "-I", ROOT / "demo.py")
        self.assertIn("Tests and diff passed", output)


if __name__ == "__main__":
    unittest.main()
