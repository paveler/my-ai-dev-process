"""Offline contract for the review cycle, including fresh final evidence."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness" if (ROOT / "harness").is_dir() else Path(__file__).parent))
import cycle

BRIEF = dict(request="set threshold", scope="pricing", exclude="billing", reuse="rate table",
             invariants="existing fees", complex=False, cases=[])
CLEAN = "No findings."


class Cycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "series"
        cycle.init(self.root, BRIEF)

    def step(self, phase, revision, answer=CLEAN, family="alpha"):
        patch = f"diff --git a/x b/x\n@@ -1 +1 @@\n-a\n+{revision}\n"
        packet, ticket = cycle.prepare(self.root, phase, patch, "repo", family)
        cycle.finish(ticket, answer, family, None, {"output": 5})
        return packet

    def test_delta_and_blind_final(self):
        self.step("full", "one", "[P1] x:1 — lost check")
        with self.assertRaises(ValueError):
            self.step("final", "one")
        cycle.decide(self.root, "F001", "fixed", "pricing", "test zero")
        with self.assertRaises(ValueError):
            self.step("delta", "one")
        delta = self.step("delta", "two")
        self.assertIn("F001", delta)
        self.assertIn("test zero", delta)
        self.assertIn("-+one", delta)
        self.assertIn("++two", delta)
        final = self.step("final", "two")
        self.assertNotIn("test zero", final)
        self.assertNotIn("F001", final)
        self.assertIn("+two", final)
        with self.assertRaises(ValueError):
            self.step("final", "two")
        stats = cycle.stats(self.root)
        self.assertEqual(stats["new_blockers"], 1)
        self.assertEqual(stats["usage"]["output"], 15)

    def test_boundaries_and_peer(self):
        root = self.root.parent / "complex"
        brief = dict(BRIEF, complex=True, cases=[dict(name="equal", input=3, expected=3)])
        cycle.init(root, brief)
        self.root = root
        with self.assertRaises(ValueError):
            self.step("full", "one")
        probe = root / "probe"
        probe.write_text("#!/bin/sh\necho 4\n")
        probe.chmod(0o700)
        with self.assertRaises(ValueError):
            cycle.probe(root, str(probe))
        probe.write_text("#!/bin/sh\ncat\n")
        cycle.probe(root, str(probe))
        self.step("full", "one")
        for phase in ("final", "cross"):
            with self.assertRaises(ValueError):
                self.step(phase, "one")
        self.step("cross", "one", family="beta")
        with self.assertRaises(ValueError):
            self.step("cross", "two", family="beta")
        self.step("final", "one")

    def test_stale_and_failure(self):
        _, ticket = cycle.prepare(self.root, "full", "one", "repo", "alpha")
        _, stale = cycle.prepare(self.root, "full", "two", "repo", "alpha")
        cycle.finish(ticket, "", "alpha", "quota", {})
        self.assertEqual(cycle.stats(self.root)["rounds"], 0)
        with self.assertRaises(ValueError):
            cycle.finish(stale, CLEAN, "alpha", None, {})
        self.step("full", "one")
        with self.assertRaises(ValueError):
            cycle.prepare(self.root, "delta", "other", "other repo", "alpha")

    def test_duplicate_regression_and_reopen(self):
        self.step("full", 1, "[P1] issue\n[P2] related\n[P1] second")
        with self.assertRaises(ValueError):
            cycle.decide(self.root, "F001", "deferred", "scope", "other feature")
        cycle.decide(self.root, "F001", "fixed", "scope", "reproduced")
        cycle.decide(self.root, "F002", "duplicate", "F001", "same input")
        cycle.decide(self.root, "F003", "regression", "scope", "fixed and checked")
        cycle.decide(self.root, "F001", "reopen", "scope", "new counterexample")
        with self.assertRaises(ValueError):
            self.step("final", 2)
        cycle.decide(self.root, "F001", "rejected", "scope", "test passes")
        data = cycle.stats(self.root)
        self.assertEqual(data["statuses"], dict(duplicate=1, regression=1, rejected=1))
        self.assertEqual(len(data["issues"]["F001"]["decisions"]), 3)
        self.assertEqual(data["new_blockers"], 0)

    def test_retry_rejected_final(self):
        self.step("full", 1)
        self.step("final", 1, "[P1] x:1 — suspected")
        cycle.decide(self.root, "F001", "rejected", "rate", "counterexample disproved")
        self.step("final", 1)
        with self.assertRaises(ValueError):
            self.step("final", 1)

    def test_sensitive_delta(self):
        self.step("full", 1)
        for path in ("oidc.rs", "admin_sso.rs", "signin.rs", "races.rs"):
            with self.subTest(path=path):
                _, ticket = cycle.prepare(self.root, "delta", f"diff --git a/{path} b/{path}\n+x",
                                          "repo", "alpha")
                self.assertTrue(ticket["risk"])

    def test_counters(self):
        events = [json.dumps(dict(type="usage.record", usage=dict(inputOther=12, output=n,
                       inputCacheRead=9, inputCacheCreation=0))) for n in (1,2)]
        totals = cycle.kimi_usage(events)
        self.assertEqual(totals, dict(calls=2, inputOther=24, output=3, inputCacheRead=18,
                                      inputCacheCreation=0))
        self.assertEqual(cycle.kimi_usage(["broken"]), {})

    def test_convergence(self):
        for n in range(1, 7):
            phase = "full" if n == 1 else "delta"
            self.step(phase, n, f"[P1] x:{n} — issue {n}")
            cycle.decide(self.root, f"F{n:03}", "fixed", "price", "verified equal")
            if n >= 2:
                with self.assertRaises(ValueError):
                    self.step("delta", n+1)
                action = {2:"group", 3:"scope", 6:"redesign"}.get(n, "experiment")
                if n >= 6:
                    with self.assertRaises(ValueError):
                        cycle.checkpoint(self.root, "experiment", "another")
                cycle.checkpoint(self.root, action, "at threshold")
        self.step("final", 7)


if __name__ == "__main__":
    unittest.main()
