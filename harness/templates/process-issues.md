# Where the process failed

Use an entry when a mistake recurs or the process itself caused a failure. An ordinary product bug needs a regression test.

First check whether the agent saw the relevant rule. Repeating a truncated instruction at the end of the same file won't help. Automate checks where possible and cover them with tests.

## Maintaining the register

1. Search by cause. For a recurrence, add the date and evidence to the existing entry.
2. Assign a permanent number to a new cause. Separate observations from hypotheses.
3. Mark the change as monitoring. Close the entry based on the next verification. Reopen it if the issue returns.

## Entry template

- **ID and title** — …
- **Date, version, and observation** — …
- **Cause or hypothesis** — …
- **Proposed change** — …
- **Verification method** — …
- **Status, recurrences, and result** — …

## Worked example

**001. A test lost a shipping requirement**

- Observation — all tests passed after the change, but a customer paid for previously free shipping.
- Cause — implementation and test changed together. Reviewers only checked the test summary.
- Change — require an explanation for changed assertions before merging. Have a reviewer check it against the pricing decision.
- Verification — run `python3 -I demo.py`. Confirm the branch check rejects the altered expectation and accepts the code fix with the original test.
- Status — the demo reproduces the automated check. It cannot measure the quality of manual review.
