---
title: Pricing evidence
type: fact
status: partially verified
updated: 2026-12-26
---
# What the demo actually verified

The final demo state covers four of the six examples in the [spec](../spec/pricing.md). These observations refer to revision `757adc7`. Run `python3 -I demo.py` in the root of the demo repository.

- **Original behavior.** [The original function](https://github.com/paveler/my-ai-dev-process/blob/757adc7b11e0783199aa4b162530a163af26b6cc/demo.py#L10-L12) includes equality. The old help page contradicted it. The [owner resolved the question](../questions/0001-boundary.md).
- **Failure.** Replacing `>=` with `>` charges 300 RUB instead of zero at the threshold. [Changing the expected value](https://github.com/paveler/my-ai-dev-process/blob/757adc7b11e0783199aa4b162530a163af26b6cc/demo.py#L68-L75) makes the tests pass, but the branch check rejects the diff. See the [process issue](../ops/process-issues.md).
- **Fix.** [Restoring the test and correcting the code](https://github.com/paveler/my-ai-dev-process/blob/757adc7b11e0783199aa4b162530a163af26b6cc/demo.py#L77-L85) first reproduces the failure, then produces a passing run.
- **Coverage.** The [test cases](https://github.com/paveler/my-ai-dev-process/blob/757adc7b11e0783199aa4b162530a163af26b6cc/demo.py#L22-L31) call standard shipping three times and express once. That gives four observations. We can infer what express would cost at the other two totals from the code, but we did not run those cases.

The following references let the validator check the original rule, express test, and fix in Git.

Code: demo/demo.py:11@757adc7b11e0783199aa4b162530a163af26b6cc

Code: demo/demo.py:30@757adc7b11e0783199aa4b162530a163af26b6cc

Code: demo/demo.py:81@757adc7b11e0783199aa4b162530a163af26b6cc

[Acceptance results](../stages/01-pricing.md)
