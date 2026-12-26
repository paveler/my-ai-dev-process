---
title: Process issues
type: ops
status: monitoring
updated: 2026-12-26
---
# 001. A test changed to match a bug

The [demo](../facts/pricing.md) shows how changing the code and the expected value together hid a violation of the [agreed rule](../decisions/0001-boundary.md).

**Cause.** The reviewer looked only at the test outcome. **Change.** Review the test diff separately, require a reason, and check the reason against the approved requirement.

**Follow-up.** On `757adc7` the command `python3 -I demo.py` rejects the changed expectation and accepts the corrected implementation. We still need to see whether a reviewer catches a plausible explanation that contradicts the request.
