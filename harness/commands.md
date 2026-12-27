# Command reference

Run from the Git repository root. The examples use `origin/main`. Replace it with another branch or a commit as needed. You can check staged instructions before the first commit.

| Arguments after `python3 -I harness/run.py` | What happens |
|---|---|
| `budget --staged` | Check staged instructions |
| `budget` | Check instructions at HEAD |
| `check origin/main` | Check the HEAD budget and request reasons for test changes |
| `review origin/main` | Print a review prompt and diff with context |
| `review origin/main --tests` | Print only flagged files and explanations from commits |
| `review origin/main --spec --path spec/price.md` | Review requirements and edge cases in a changed file |
| `review origin/main --challenge` | Ask for a counterexample to the decision |
| `review origin/main --kimi` | **Send the diff to a model** through [Kimi Code CLI](review.md#run-a-review-from-the-terminal) |
| `round origin/main open "Reproduced the pricing error at 3000"` | Log open findings for this revision |
| `round origin/main clean "Verified both rates and all three totals"` | Record the verdict and close the series |

Exit code 0 means the command finished successfully. Budget violations, missing reasons, and Git read errors return 1. Invalid arguments return 2. A successful `review` or `round` command does not authorize a merge.

`--spec`, `--challenge`, and `--tests` are mutually exclusive. Repeat `--path` to select multiple paths except with `--tests`. Without `--kimi` or `--adapter` the command stays local. Kimi uses the bundled profile. The client's exit status is separate from the review verdict.

Install the [local commit check](public.md) separately. Use the [handoff checklist](done/SKILL.md) before delivery.

## When a test gets flagged

1. Compare the expectation with the original requirement. If the agent adapted the test to a bug, restore the assertion, reproduce the failure, and fix the implementation.
2. For an intentional change, add one line per file to the commit body. The full path from the repository root must match. Follow it with a space, an em dash, another space, and at least ten characters of explanation.

   ```text
   Test-change: tests/test_delivery.py — The owner approved a new threshold of 3500 RUB.
   ```

3. Verify the reason manually. The trailer must appear on the last edit to this path or a descendant commit. Reference the decision when the requirement changes. Keep private references in the wiki. A refactor can explain how the replacement covers the old check.

Use the old path for deletions and moves. The check treats renames as deletion plus addition. Use UTF-8 paths without line breaks. The check stops if it cannot parse a path.

### What the test heuristic can see

The guard reads diff lines. It looks for removed assertions and tests, explicit skips, focused runs and early exits in recognizable test bodies. It also checks removals of named constant definitions and changes to common mock settings in existing tests. A new assertion using a constant is allowed. Changing an existing fixture, snapshot or golden file calls for review.

The [regression examples](../tests/test_evidence.py) define the tested syntax, including common setup hooks, Go test receivers and single-line JUnit data annotations. A returned JavaScript expectation often represents an asynchronous assertion. The guard allows a simple returned expectation immediately before a simple `});` callback terminator. Multiline literals, project-specific wrappers, generated tests, aliasing, dynamic inputs and nested helpers can still fool line-based detection. Check the complete diff and observed cases before accepting a change.

## Before committing

Call `python3 -I harness/run.py budget --staged` from your existing pre-commit hook and propagate a nonzero exit code. Preserve the rest of the hook. Adjust the constants at the top of the script for your client's instruction loading rules.

## Test the kit

```sh
python3 -I -m unittest discover -s tests -v
```

Tests use temporary Git repositories and synthetic data. They require no network access.

## Acceptance evidence

`check BASE` compares the committed spec trees (`wiki/spec` and `examples/project-wiki/wiki/spec`) with the merge base. An implementation PR cannot change them, even by retaining `status: approved`. Use a separate owner-reviewed spec change, then rebase. Protect that approval path and the CI configuration with repository permissions. Load the runner from a protected revision in a separate job without secrets. A contributor who controls the runner, the approval ref or the stored verdict can forge evidence.

Select the target explicitly to run candidate code. The plain diff check never executes it.

```sh
python3 -I harness/run.py coverage origin/main --target demo --report /tmp/demo.json
python3 -I harness/run.py check origin/main --target atdd --report /tmp/quotes.json
```

The demo runner recreates the exercise and instruments calls in its final suite. The ATDD runner reads stdout from the committed CLI. Both use the approved table at the supplied base and report code and spec commits, target, expected and observed values, failures and omissions. Any missing or incorrect price fails. A report is output only. CI selects the required targets. The intentionally incomplete demo runs as a regression test and blocks changes to `demo.py` until all six observations exist.

For a separate wiki, give the owner-approved Markdown page one executable case block. Keep commands small and deterministic. This example expects a trailing newline.

```acceptance
[{"case":"boundary","argv":["python3","-I","rate.py","3000"],"stdout":"0\n","exit":0}]
```

```sh
python3 -I harness/run.py check origin/main --wiki ../wiki --approved "$OWNER_SHA" --spec-path wiki/spec/rate.md --report /tmp/rate.json
```

The approved page must match wiki HEAD and the working file. The runner starts each command in a disposable clone at the code commit. It compares exact text and exit status. Timeout or launch failure leaves a missing case. Use a dedicated worker for execution. A temporary directory provides no sandbox. Only the owner or trusted CI supplies the approved commit, required pages and commands. Plain prose still needs manual verification.

## Review evidence

Add `--cycle /absolute/private/directory --phase full|cross|delta|final` for [managed reviews](cycle.md). Only `final` can satisfy the branch gate. A standalone full branch review is treated as final. Older reports without a phase need a fresh review.

```sh
python3 -I harness/run.py review origin/main --adapter cmd --cmd /opt/team/reviewer --artifact /tmp/review.json
python3 -I harness/run.py check origin/main --require-review /tmp/review.json
```

An approved executable reads the prompt and diff on stdin in a temporary directory. Exit zero and exactly `No findings.` means clean. Other text means open. Exit 3 denotes quota, 4 authorization, other failures and empty output mean unavailable. `--adapter kimi` and `--kimi` use the read-only profile. The default output is under `~/.local/state/ai-review/`. Use an explicit path outside the checkout to transfer a verdict via trusted CI storage. Protect access because findings may quote the diff.

The gate compares the merge base, HEAD and diff digest. Only a clean full review qualifies. Partial runs, findings and unavailable reviews cannot pass. Record reproduction and disposition in the note and reproduced fields of the review record, preserving the original findings. Recheck the final diff. A matching JSON file proves consistency only. Its origin must be verified separately. The local round counter cannot approve a revision.

## Fresh session

`python3 -I harness/run.py smoke --cmd /opt/team/fresh-session` copies only the sample wiki, sets a temporary HOME and pipes a fixed question to an executable. Configure it for a fresh, read-only session with no previous conversation. It returns JSON with the [four evaluation fields](../examples/eval/) and a `sources` array of paths. The check rejects edits, wrong answers and missing sources. Review citation quality yourself. Offline tests exercise the protocol with a stub.

`python3 -I examples/project-wiki/tools/check_wiki.py --repo demo=. --fresh` warns when a current fact cites a commit outside HEAD history or the surrounding fragment disappeared. A simple line shift is fine. Mark historical facts `status: historical` to retain only the original citation check. Warnings require human interpretation.
