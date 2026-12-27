# Review a series of revisions

Use a cycle for architecture changes and work likely to need several fixes. A [single review](review.md#one-pass) still works for a small change. Keep each cycle in a separate private directory outside the repository. Use one writer. The directory contains the patch, inputs, decisions and findings, which may include restricted material. Protect the directory like the source code.

## Agree on scope and check boundary cases

Start from the [queue example](../examples/review/brief.json). The owner wants one worker to stay available for interactive requests. A background job can start with two idle workers. A stale measurement must stop admissions until readings recover.

```sh
C="$HOME/.local/state/reviews/queue-trial"
python3 -I harness/cycle.py init "$C" examples/review/brief.json
python3 -I harness/cycle.py probe "$C" "$PWD/examples/review/probe.py"
```

For real work use a fresh directory and your own brief. Specify the request, scope, exclusions, mechanisms to reuse and invariants. Set `complex` to true for architecture changes or interactions across high-risk contracts. Before the first call, run a decision table for numerical rules, state transitions, failure recovery and combinations of inputs. A complex review requires at least one case. Test either side of a threshold and the threshold itself.

The trusted probe receives a case's `input` as JSON on stdin and prints one JSON value. Every value must match its approved `expected` value before review. Run only an executable you trust. The [reference calculation](../examples/review/probe.py) tests the table. Test the implementation separately against the same approved examples. A change to the agreed boundary needs an owner decision and a new baseline. Track unrelated proposals separately.

## Review the change

Commit on a branch. Keep the repository, merge base, scope and selected paths stable. Each command without an adapter previews the material locally. A preview creates no findings or review evidence. Use a trusted command in an approved environment to record the response. Explicitly authorize every external transfer. The commands below assume a branch with a real change and two local reviewer executables that you supply.

```sh
python3 -I harness/run.py review origin/main --cycle "$C" --phase full
python3 -I harness/run.py review origin/main --cycle "$C" --phase full \
  --adapter cmd --cmd /opt/team/reviewer --family alpha
python3 -I harness/cycle.py stats "$C"
```

| Phase | What the reviewer gets | When to use it |
|---|---|---|
| `full` | The agreed brief, cases and entire selected patch | Once at the start |
| `cross` | The same requirements and current patch, without findings or judgments | Once for complex tasks after the first triage and fixes, even if the first report was clean. Use another model family. |
| `delta` | Changes since the last completed review, nearby lines, IDs and prior decisions | Check fixes and adjacent regressions. An unchanged patch stops locally. |
| `final` | A fresh, complete review without previous decisions | After fixes, on the exact revision for handoff. Only an unrestricted clean final review can pass the branch check. |

Use a separate cycle for a spec with `--spec --path spec/queue.md` on every pass. Review changed tests separately with `--tests`. Keep review notes outside the patch so the final reviewer can start fresh. Ask for missing evidence when local context is insufficient.

## Resolve findings before another call

A report should have one finding per line, for example `[P1] queue.py:18 — the retry path consumes the last worker`. Only the exact response `No findings.` is clean. Every other nonempty line gets an ID. Resolve the actual IDs in your report. The following commands illustrate individual steps.

```sh
python3 -I harness/cycle.py decide "$C" F001 fixed admission "Retry now passes the one-worker regression test"
python3 -I harness/cycle.py decide "$C" F002 duplicate F001 "Same input and admission path"
python3 -I harness/run.py review origin/main --cycle "$C" --phase cross \
  --adapter cmd --cmd /opt/team/independent --family beta
```

Use `fixed` for a reproduced and verified repair, `regression` for a repaired defect introduced by an earlier fix, and `rejected` with evidence that refutes the finding. For `duplicate`, cite the earlier ID instead of the mechanism. Use `deferred` only for a P2/P3 proposal outside the agreed scope and link its separate task. Use `reopen` with a new counterexample or changed premise. Keep confirmed defects open until their fixes pass. Record decisions against the original requirement. A model's severity is a claim to verify.

After committing further fixes, inspect the delta. The outer plus and minus signs compare two versions of a Git patch. If a file disappears, the removed part remains visible. A command adapter receives `REVIEW_EFFORT=low` for an ordinary delta and `high` for other phases. Recognizable risks raise the level. Add `--high` for migration, data loss, permissions or concurrency hazards that require judgment. The adapter must honor the request. With Kimi, use `--kimi` instead of the adapter and family flags when authorized.

```sh
python3 -I harness/run.py review origin/main --cycle "$C" --phase delta \
  --adapter cmd --cmd /opt/team/reviewer --family alpha
python3 -I harness/run.py review origin/main --cycle "$C" --phase final \
  --adapter cmd --cmd /opt/team/reviewer --family alpha --artifact "$C/final.json"
python3 -I harness/run.py check origin/main --require-review "$C/final.json"
```

## When the review stalls

The next call stops until the reviewer’s findings have dispositions and any required checkpoint has evidence. Count completed reports with findings. Failures and previews do not advance the snapshot. The cycle handles its own rounds, so skip the manual `round` log.

| Reports with findings | Checkpoint | Required evidence |
|---|---|---|
| 2 | `group` | Related mechanisms and the test covering the whole class |
| 3 | `scope` | Repeated issues, regressions and any proposals moved to another task |
| 4 onward | `experiment`, `change-family`, `simplify`, `split` or `owner` | How the method changed and what was observed |
| 6 onward with a confirmed blocker or unclassified finding | `redesign`, `split` or `owner` | A design change, a smaller task or a specific owner decision |

```sh
python3 -I harness/cycle.py checkpoint "$C" group "Checked both fresh and retried jobs against the same capacity table"
```

The runner checks the action and that evidence is present. A human verifies its substance. A checkpoint never clears an issue. A family label is supplied by the operator. Verify the actual model and the origin of the [review evidence](commands.md#review-evidence).

## Measure the cost

`stats` reports confirmed new P0/P1 fixes, rejected findings, duplicates, regressions and unresolved IDs. Each attempt records the sizes of the complete patch, its delta and the packet in bytes. On the first pass, the whole patch counts as the delta. Kimi usage comes from the current session's usage events when available. A trusted command adapter can emit one line on stderr such as `REVIEW_USAGE={"calls":2,"inputOther":450,"inputCacheRead":800,"inputCacheCreation":0,"output":120}`. Missing data appears in `missing_usage`. Compare usage per confirmed blocker alongside missed cases and regressions. Token totals alone cannot establish subscription cost or review quality.
