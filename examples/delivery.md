# One line in a test

The [demo](../demo.py) uses a fictional requirement and whole rubles.

> Add express shipping for 500 RUB at any order total. Standard shipping stays free from 3,000 RUB, otherwise it costs 300 RUB.

## Before coding

Keep the existing function and add an optional argument. Calls without that argument must return the original result. Two fixed rates fit in one function. A rate catalog, admin interface, and data migration are outside the task.

| Order total (RUB) | Standard | Express |
|---:|---:|---:|
| 2,999 | 300 | 500 |
| 3,000 | 0 | 500 |
| 3,001 | 0 | 500 |

## How the bug passed the suite

The calculation lost the equality case.

```diff
-    return 0 if total >= 3000 else 300
+    return 0 if total > 3000 else 300
```

The test caught the error. The next change made the suite pass.

```diff
-        self.assertEqual(fee(3000), 0)
+        self.assertEqual(fee(3000), 300)
```

The branch check stops at the second change. The author could add `Test-change: test_delivery.py — Shipping now costs 300 below 3001`, but the owner never approved that rule. The reviewer asks the author to restore the original expectation.

## Fix

Restore the assertion and run `python3 -I -B -m unittest discover` inside the temporary project. The failure is `300 != 0`. Restore `>=` and repeat the command. Both the original test and the express test pass.

## What the run actually proved

| Promise | Check | Outcome |
|---|---|---|
| Preserve standard rates | Call with 2,999, 3,000, and 3,001 | 300, 0, and 0 RUB |
| Express costs 500 RUB | Call with 3,000 | 500 RUB |
| Express also costs 500 at other totals | No other express calls in this run | Unverified |

The gap is intentional. Try adding the other two totals to `EXPRESS` in `demo.py` and repeat the experiment.
