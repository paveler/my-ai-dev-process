# Independent review

I use Codex to write code and Kimi to review the diff. If a serious question survives review and testing, I may ask Grok one narrowly scoped question, such as whether two operations can both sell the last item. You can use different models or work with a colleague.

The reviewer starts with a fresh context. Provide the requirement, acceptance criteria, exact revision, and changes. Leave the author's explanation of why everything should work out of the first pass.

Models in the same family can share blind spots even in separate sessions. For instance, both might take a successful API response as proof that an order was saved. That's why I choose a different model family for review. I still ask the agent to read the order back and compare its contents.

For repeated fixes or architecture changes, use the [review cycle](cycle.md) from the start. Complex tasks get an independent second family after the first triage. A separate question about a serious unresolved risk is still available for ordinary work.

## One pass

1. Commit the changes on your branch. Run `git status --short` and confirm that all intended files are included. Check the PR base.
2. Prepare the review locally.

   ```sh
   python3 -I harness/run.py review origin/main
   ```

3. Inspect the output before sharing. A diff includes context, removed lines, and sometimes sensitive material. Use an authorized environment. Keep restricted code inside its approved boundary.
4. For manual review, include the requirement and criteria. Ask for verifiable findings. Give the reviewer read-only access. The author makes the corrections. Configure tool permissions in the agent client. By default the script prints text locally.
5. For each finding, identify an input that triggers it. Confirm it with a test or explain why it cannot happen. Record the result against the reviewed revision before the next commit.

   ```sh
   python3 -I harness/run.py round origin/main open "Reproduced the shipping bug at 3000 RUB"
   ```

6. Fix confirmed defects and review the final diff. Once no findings remain open, record the result.

   ```sh
   python3 -I harness/run.py round origin/main clean "Checked both rates at three totals"
   ```

`round` records your judgment. It never calls a model or verifies that review took place. If the CLI fails, quota runs out, or no response arrives, report the gap and skip recording a round. Repeating the same tree does not add another open round.

## When the author changed tests

```sh
python3 -I harness/run.py review origin/main --tests
```

Review flagged files separately. Trace the explanation back to the decision. Find an input that would have failed before and passes now. That can be intentional, for instance when a customer requested a rate change. Check the original source.

| Verdict | Action |
|---|---|
| Justified | Test the new boundaries and adjacent cases |
| Lost coverage | Restore the assertion and fix the implementation |
| Insufficient evidence | Find the decision or ask the owner |

## Before round five

For a manual series, the fourth distinct revision with open findings triggers a reminder. The [managed cycle](cycle.md#when-the-review-stalls) enforces checkpoints before another call. Record the decision at the end of the note.

- **Same defect again.** Obtain a reproducible test first.
- **Every fix breaks a neighboring case.** Simplify the design or split the change.
- **New requirements keep appearing.** Move them to a separate task.
- **The models disagree.** Isolate one question and test it. The owner decides product choices.

The round count never authorizes a merge. Open blockers still apply. Record process failures in the [issue register](templates/process-issues.md).

The log is local. Locate it with `git rev-parse --git-path ai-review.jsonl`. A series belongs to a branch name in the current worktree. Entries contain version identifiers and your note. Keep secrets out. Reusing a branch name with an unfinished series continues its count. Concurrent writes are unsynchronized.

## Run a review from the terminal

By default the command prints material locally. **`--kimi` starts Kimi Code CLI and sends the selected diff to the model.** You need permission to share it, a configured `kimi` on PATH, and the [review profile](reviewer.md). This may consume paid quota. Stay in local mode for restricted code.

Preview the material first. For sensitive branches pin the base by hash and verify that HEAD is unchanged between preview and execution.

```sh
python3 -I harness/run.py review origin/main
python3 -I harness/run.py review origin/main --kimi
```

Each invocation requests one report. The author tests findings, records a verdict with `round`, fixes confirmed issues, commits, and repeats the review on the new revision. The adapter makes no code edits or merge decisions. Exit code 0 means the command succeeded. The report may still contain blockers. Empty output, launch failures, or quota limits cannot count as a clean verdict.

The CLI starts in a separate temporary directory containing the review material. With `--tests` that includes the author's explanations from commits. The directory is removed after the call. The client and provider may keep logs. The profile allows reading, searching, and listing files. It provides no filesystem sandbox. Use a trusted profile in an approved environment. Never enable external calls automatically on arbitrary PRs.

### Review a spec before implementation

```sh
python3 -I harness/run.py review origin/main --spec --path spec/price.md --path decisions/price.md
```

Supply changed files relative to the repository root. Directories also work. To isolate your changes, use a separate branch and files. The entire committed diff of each selected file is included along with surrounding lines. Put the criteria and rationale in the diff or a separately approved manual brief. If they are absent, the author must check the findings against the source. To run the CLI after inspection, add `--kimi`.

### Challenge the decision itself

```sh
python3 -I harness/run.py review origin/main --challenge
```

Start fresh with a falsifiable claim such as “Pressing the button twice cannot create a second order.” Ask the reviewer to find a sequence of events that would disprove it. The author runs an experiment. Two concurrent calls that create two records with the same order number disprove the claim. Identical responses alone tell you little. Inspect the stored data. If an experiment is impossible, keep the risk open.
