"""Adversarial changes in disposable repositories."""
import json
from pathlib import Path
import unittest
import tempfile
import test_process


class Evidence(unittest.TestCase):
    setUp = test_process.Process.setUp
    write = test_process.Process.write
    run_cmd = test_process.Process.run_cmd
    commit = test_process.Process.commit
    tool = test_process.Process.tool

    def test_silent_changes(self):
        paths = ["tests/skip.py", "tests/early.py", "tests/loop.py", "tests/values.py",
                 "conftest.py", "fixtures/rates.json", "__snapshots__/rate.snap",
                 "price.golden", "tests/mocks.py", "tests/empty.py", "inline.rs"]
        for name in paths:
            self.write(name, "EXPECTED = 30\n")
        self.commit("previous expectations")
        for name, body in zip(paths, ["self.skipTest('later')", "return", "continue",
                                     "EXPECTED = 40", "value = 3", "[]", "{}", "3",
                                     "mock.return_value = 4"]):
            self.write(name, "def test_it():\n    " + body + "\n")
        (self.repo / "tests/empty.py").unlink()
        self.write("inline.rs", "#[test]\nfn price() { if missing() { return; } }\n")
        self.commit("bypass checks")
        out = self.tool("check", "HEAD~", status=1)
        for name in paths:
            self.assertIn(name, out)

    def test_helper_and_returned_expectation(self):
        self.write("ui/fee.test.ts", "function helper() { return 2; }\nit('price', () => {\n    return expect(helper()).toBe(2);\n});\n")
        self.write("tests/helper.rs", "fn helper() -> i32 { return 2; }\n")
        self.commit("new tests and helpers")
        self.tool("check", "main")

    def test_quoted_brace(self):
        self.write("inline.rs", '#[test]\nfn price() {\n    let text = "}";\n    return;\n}\n')
        self.commit("return after a literal brace")
        self.assertIn("early test exit", self.tool("check", "main", status=1))

    def test_suite_registration_and_setup(self):
        self.write("ui/first.test.ts", "describe('rates', () => {\n  return;\n});\n")
        self.write("ui/setup.test.ts", "beforeEach(() => {\n  return;\n});\n")
        self.write("RateTest.java", "@BeforeEach\nvoid setUp() {\n  return;\n}\n")
        self.commit("interrupt registration and setup")
        out = self.tool("check", "main", status=1)
        for path in ("ui/first.test.ts", "ui/setup.test.ts", "RateTest.java"):
            self.assertIn(path, out)

    def test_new_assertion_in_existing_file(self):
        source = "#[test]\nfn status() {\n}\n"
        self.write("tests/status.rs", source)
        self.commit("start test")
        self.write("tests/status.rs", source.replace("}", "    const EXPECTED: u16 = 200;\n    assert_eq!(StatusCode::OK, EXPECTED);\n}"))
        self.commit("increase coverage")
        self.tool("check", "HEAD~")

    def test_go_receivers_and_examples(self):
        self.write("rate_test.go", "func (s *Suite) TestPrice() {\n    return\n}\n")
        self.write("example_test.go", "func ExamplePrice() {\n    return\n}\n")
        self.commit("skip Go bodies")
        out = self.tool("check", "main", status=1)
        self.assertIn("rate_test.go", out)
        self.assertIn("example_test.go", out)

    def test_language_boundaries(self):
        self.write("fee.test.ts", "const fee = {\n EXPECTED: 200,\n};")
        self.commit("expected key")
        self.write("fee.test.ts", "const fee = {\n EXPECTED: 100,\n};")
        self.write("FeeTest.java", '@ParameterizedTest\n@CsvSource({"1,2"})\nvoid cost(int a,int b) {\n return;\n}')
        self.write("test_balance.py", "def test_fee():\n    return expect(value)\n")
        self.commit("hide expectations")
        out = self.tool("check", "HEAD~", status=1)
        for path in ("fee.test.ts", "FeeTest.java", "test_balance.py"):
            self.assertIn(path, out)

    def test_shadow_and_method_removal(self):
        body = "EXPECTED = 1\ndef test_price():\n    assert price() == EXPECTED\n"
        self.write("test_rate.py", body)
        self.write("rate_test.go", "package rates\nfunc (s *Rates) TestPrice() { check() }\n")
        self.commit("original checks")
        self.write("test_rate.py", body.replace("    assert", "    EXPECTED = 0\n    assert"))
        self.write("rate_test.go", "package rates\n")
        self.commit("bypass checks")
        out = self.tool("check", "HEAD~", status=1)
        self.assertIn("rate_test.go", out)
        self.assertIn("test_rate.py", out)

    def test_multiline_constant(self):
        src = "const EXPECTED: [i32; 2] = [\n    0,\n    300,\n];\n"
        self.write("tests/fees.rs", src)
        self.commit("original array")
        self.write("tests/fees.rs", src.replace("300", "301"))
        self.commit("different expectation")
        self.assertIn("constant", self.tool("check", "HEAD~", status=1))

    def test_assignment_and_exit_variants(self):
        mutations = ["EXPECTED += 1", "EXPECTED[0] = 2", "EXPECTED.value = 2"]
        for i in range(3):
            self.write(f"test_{i}.py", "EXPECTED = 0\n")
        self.write("rate_test.go", "var EXPECTED = 1\n")
        self.commit("old values")
        for i, change in enumerate(mutations):
            self.write(f"test_{i}.py", "EXPECTED = 0\n" + change + "\n")
        samples = {
            "rate_test.go": "var EXPECTED = 1\nfunc TestFee(t *testing.T) {\n EXPECTED := 0\n}\n",
            "early.test.ts": "it('fee', () => {\n return expect(x).toBe(1);\n expect(y).toBe(2);\n});",
            "ManyTest.java": "@RepeatedTest(2)\nvoid check() { return; }",
            "CostTest.java": '@ParameterizedTest\n@CsvSource({"1,2"}) void cost() { return; }',
        }
        for name, value in samples.items():
            self.write(name, value)
        self.commit("unreachable or changed expectations")
        out = self.tool("check", "HEAD~", status=1)
        for name in [*samples, "test_0.py", "test_1.py", "test_2.py"]:
            self.assertIn(name, out)

    def test_nested_return(self):
        self.write("fee.test.js", "it('rate', () => {\n if (ok) {\n  return expect(x).toBe(1);\n }\n expect(y).toBe(2);\n});")
        self.commit("return from a nested block")
        self.assertIn("early test exit", self.tool("check", "main", status=1))

    def test_new_constant(self):
        self.write("tests/test_rate.py", "EXPECTED = 0\ndef test_rate():\n    assert rate() == EXPECTED\n")
        self.commit("new coverage")
        self.tool("check", "main")

    def test_loop_break(self):
        self.write("tests/test_loop.py", "def test_fee():\n    for case in cases:\n        break\n")
        self.commit("stop loop")
        self.assertIn("early test exit", self.tool("check", "main", status=1))

    def test_stale_reason(self):
        self.commit_with_reason()
        self.write("tests/café 1.py", "def test_fee():\n    assert True\n")
        self.commit("replace check again")
        self.assertIn("Test-change:", self.tool("check", "main", status=1))

    def commit_with_reason(self):
        self.write("tests/café 1.py", "def test_fee():\n    assert fee(3000) == 3\n")
        self.commit("update\n\nTest-change: tests/café 1.py — a previous requirement")
        self.tool("check", "main")

    def test_multiline_signature(self):
        self.write("tests/test_price.py", "def test_fee(\n    self,\n):\n    return\n")
        self.commit("exit before the check")
        self.assertIn("tests/test_price.py", self.tool("check", "main", status=1))

    def test_dirty_warning(self):
        self.write("tests/local.py", "pass")
        self.assertIn("tests/local.py", self.tool("check", "main"))

    def test_spec_rewrite(self):
        path = "examples/project-wiki/wiki/spec/pricing.md"
        self.write(path, (test_process.ROOT / path).read_text())
        self.commit("approved")
        self.write(path, (self.repo / path).read_text().replace("500", "400"))
        self.write("wiki/spec/new.md", "another spec")
        self.commit("still marked approved")
        self.assertNotIn("\0", self.tool("check", "HEAD~", status=1))
        self.assertIn(path, self.tool("check", "HEAD~", status=1))

    def test_runs_are_separate(self):
        for name in ("demo.py", "examples/atdd/quote.py", "examples/project-wiki/wiki/spec/pricing.md"):
            self.write(name, (test_process.ROOT / name).read_text())
        self.commit("approved")
        self.run_cmd("git", "branch", "approved")
        self.write("examples/atdd/quote.py", (self.repo / "examples/atdd/quote.py").read_text().replace("500", "400"))
        out = self.tool("check", "approved", "--target", "demo", status=1)
        self.assertIn("4/6", out)
        self.assertIn("2999/express, 3001/express", out)
        self.assertIn("6/6", self.tool("coverage", "approved", "--target", "atdd", "--report", "result"))
        report = json.loads((self.repo / "result").read_text())
        self.assertEqual(report["head"], self.run_cmd("git", "rev-parse", "HEAD").strip())
        self.assertEqual(len(report["cases"]), 6)
        self.commit("broken price")
        self.assertIn("Failed:", self.tool("check", "approved", "--target", "atdd", status=1))

    def test_approved_cases(self):
        args = ("check", "main", "--spec-path", "plan.md", "--approved", "main")
        self.write("plan.md", '```acceptance\n[{"case":"rate","argv":["python3","-I","rate.py"],"stdout":"3\\n"}]\n```\n')
        self.write("rate.py", "print(3)")
        self.commit("approved")
        self.run_cmd("git", "branch", "-f", "main", "HEAD")
        self.tool(*args)
        self.write("rate.py", r"import sys; sys.stdout.buffer.write(b'3\r\n')")
        self.commit("different line endings")
        self.assertIn("Failed: rate", self.tool(*args, status=1))
        self.write("rate.py", "print(4)")
        self.commit("wrong")
        self.assertIn("Failed: rate", self.tool(*args, status=1))
        self.write("plan.md", (self.repo / "plan.md").read_text().replace("3\\n", "4\\n"))
        self.commit("rewrite expectation")
        self.assertIn("differs from approved", self.tool(*args, status=1))

    def client(self, body):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        cli = Path(temp.name) / "client"
        cli.write_text("#!/bin/sh\n" + body + "\n")
        cli.chmod(0o700)
        return cli

    def test_cycle_adapter(self):
        self.write("new", "one")
        self.commit("revision")
        cli = self.client("""cat > "$0.input"
echo 'REVIEW_USAGE={"calls":1,"output":15}' >&2
echo 'No findings.'""")
        folder = cli.parent
        report = folder / "artifact"
        root = folder / "state"
        brief = folder / "brief"
        brief.write_text(json.dumps(dict(request="rate", scope="delivery", exclude="billing",
                                         reuse="table", invariants="fees", complex=False)))
        self.run_cmd("python3", "-I", test_process.ROOT / "harness/cycle.py", "init", root, brief)
        run = ("review", "main", "--adapter", "cmd", "--cmd", cli, "--family", "alpha",
               "--artifact", report, "--cycle", root, "--phase")
        check = ("check", "main", "--require-review", report)
        self.tool(*run, "full")
        self.tool(*check, status=1)
        self.write("new", "two")
        self.commit("change")
        self.tool(*run, "delta")
        self.assertIn("-+one", (folder / "client.input").read_text())
        self.assertEqual(json.loads(report.read_text())["effort"], "low")
        self.tool(*check, status=1)
        self.tool(*run, "final")
        self.tool(*check)
        self.assertEqual(json.loads(report.read_text())["usage"]["output"], 15)
        self.assertNotIn("Prior decisions:", (folder / "client.input").read_text())
        self.tool(*run, "final", status=1)

    def test_verdict(self):
        self.write("new", "code")
        self.commit("revision")
        cli = self.client("cat >/dev/null; echo 'No findings.'")
        report = cli.with_name("result")
        run = ("review", "main", "--adapter", "cmd", "--cmd", cli, "--artifact", report)
        check = ("check", "main", "--require-review", report)
        self.tool(*run, "--path", "new")
        self.tool(*check, status=1)
        self.tool(*run)
        self.tool(*check)
        self.write("new", "update")
        self.commit("revision two")
        self.assertIn("stale", self.tool(*check, status=1))
        for n, reason in [(3, "quota"), (4, "auth"), (1, "fail")]:
            cli.write_text(f"#!/bin/sh\nexit {n}\n")
            self.tool(*run, status=1)
            self.assertEqual(json.loads(report.read_text())["reason"], reason)
            self.tool(*check, status=1)

    def test_smoke(self):
        data = dict(fee=0, remaining="2999|3001", accepted="no", coupons_block="no",
                    sources=["wiki/spec/pricing.md", "wiki/facts/pricing.md", "wiki/questions/0002-coupons.md"])
        cli = self.client("test -f AGENTS.md && test ! -e ../eval && echo '" + json.dumps(data) + "'")
        self.tool("smoke", "--cmd", cli)
        data.update(accepted="yes")
        self.tool("smoke", "--cmd", self.client("echo '" + json.dumps(data) + "'"), status=1)

    def test_freshness(self):
        import shutil
        root = self.repo / "example"
        shutil.copytree(test_process.ROOT / "examples/project-wiki", root)
        self.write("fee", "a\nb\nc\nd\ne\nf\n")
        self.commit("cited")
        rev = self.run_cmd("git", "rev-parse", "HEAD").strip()
        page = root / "wiki/facts/pricing.md"
        page.write_text(page.read_text().split("Code:")[0] + f"Code: demo/fee:3@{rev}\n")
        check = ("python3", "-I", root / "tools/check_wiki.py", "--repo", "demo=.", "--fresh")
        self.write("fee", "import\na\nb\nc\nd\ne\nf\n")
        self.commit("line shift")
        self.assertNotIn("stale", self.run_cmd(*check))
        self.write("fee", "import\na\nb\nc\nother\ne\nf\n")
        self.commit("nearby edit")
        self.assertIn("stale", self.run_cmd(*check))
