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

`--spec`, `--challenge`, and `--tests` are mutually exclusive. Repeat `--path` to select multiple paths except with `--tests`. Without `--kimi` the command stays local. External review needs the bundled profile. The client's exit status is separate from the review verdict.

Install the [local commit check](public.md) separately. Use the [handoff checklist](done/SKILL.md) before delivery.

## When a test gets flagged

1. Compare the expectation with the original requirement. If the agent adapted the test to a bug, restore the assertion, reproduce the failure, and fix the implementation.
2. For an intentional change, add one line per file to the commit body. The full path from the repository root must match. Follow it with a space, an em dash, another space, and at least ten characters of explanation.

   ```text
   Test-change: tests/test_delivery.py — The owner approved a new threshold of 3500 RUB.
   ```

3. Verify the reason manually. The script searches non-merge commits on the branch. An old explanation may be unrelated to a later edit of the same file.

Use the old path for deletions and moves. The check treats renames as deletion plus addition. Use UTF-8 paths without line breaks. The check stops if it cannot parse a path.

## Before committing

Call `python3 -I harness/run.py budget --staged` from your existing pre-commit hook and propagate a nonzero exit code. Preserve the rest of the hook. Adjust the constants at the top of the script for your client's instruction loading rules.

## Test the kit

```sh
python3 -I -m unittest discover -s tests -v
```

Tests use temporary Git repositories and synthetic data. They require no network access.
