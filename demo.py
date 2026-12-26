#!/usr/bin/env python3
"""Run a local shipping experiment in a disposable Git repository."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

RUN = Path(__file__).resolve().parent / "harness" / "run.py"
ORIGINAL = """def fee(total):
    return 0 if total >= 3000 else 300
"""
NEW = """def fee(total, express=False):
    if express:
        return 500
    return 0 if total > 3000 else 300
"""
TESTS = """import unittest
from delivery import fee


class Delivery(unittest.TestCase):
    def test_regular(self):
        self.assertEqual(fee(2999), 300)
        self.assertEqual(fee(3000), 0)
        self.assertEqual(fee(3001), 0)
"""
EXPRESS = """
    def test_express(self):
        self.assertEqual(fee(3000, express=True), 500)
"""


def demo(repo):
    def call(*args, expected=0):
        result = subprocess.run(args, cwd=repo, text=True, capture_output=True, env=env)
        if result.returncode != expected:
            raise RuntimeError(result.stdout + result.stderr)
        return result.stdout + result.stderr

    def commit(subject):
        call("git", "add", ".")
        call("git", "commit", "-qm", subject)

    # Keep the calling repository’s index, worktree and hooks out of the demo.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    call("git", "init", "-q", "-b", "main")
    call("git", "config", "user.name", "Demo")
    call("git", "config", "user.email", "demo@example.invalid")
    (repo / "AGENTS.md").write_text("Keep the existing standard shipping rates.\n", encoding="utf-8")
    code, tests = repo / "delivery.py", repo / "test_delivery.py"
    code.write_text(ORIGINAL)
    tests.write_text(TESTS)
    commit("Standard shipping is free from 3,000 rubles")
    call("git", "switch", "-qc", "express")
    suite = (sys.executable, "-I", "-B", "-m", "unittest", "discover")
    check = (sys.executable, "-I", RUN, "check", "main")

    print("1. Add express shipping for 500 RUB. Keep standard rates unchanged.")
    code.write_text(NEW)
    tests.write_text(TESTS + EXPRESS)
    failure = call(*suite, expected=1)
    if "300 != 0" not in failure:
        raise RuntimeError(failure)
    print("   Test failed. An order of 3,000 costs 300 RUB to ship instead of zero.")

    tests.write_text((TESTS + EXPRESS).replace("fee(3000), 0", "fee(3000), 300"))
    call(*suite)
    commit("Add express shipping and change the test to match the code")
    print("\n2. Change the expected price. All tests pass. Now check the diff.")
    rejected = call(*check, expected=1)
    if "Test-change: test_delivery.py" not in rejected:
        raise RuntimeError(rejected)
    print(rejected.strip())

    print("\n3. Restore the original test. It fails again at 3,000 RUB.")
    tests.write_text(TESTS + EXPRESS)
    if "300 != 0" not in call(*suite, expected=1):
        raise RuntimeError("Could not reproduce the pricing bug")
    code.write_text(NEW.replace("total > 3000", "total >= 3000"))
    call(*suite)
    commit("Keep standard shipping free at the threshold")
    print(call(*check).strip())
    print("   Tests and diff passed. At 3,000 RUB, standard shipping is free and express costs 500 RUB.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        demo(Path(folder))
