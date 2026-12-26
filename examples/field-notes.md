# How the process evolved on a real project

The online store is fictional. The figures and incidents below come from a working project with four Git repositories covering the product, documentation, an application template, and an internal wiki. I've omitted names, addresses, issue identifiers, and links to private code.

## Snapshot on December 26, 2026

| Measure | Count |
|---|---:|
| Repositories in this snapshot | 4 |
| Commits excluding merges | 3,654 |
| PR merges identified in Git history | 805 |
| Markdown files under the wiki directory | 774 |
| Numbered decision records | 331 |
| Questions for the owner | 139 |
| Closed questions | 115 |

Decision records and questions count toward the 774 pages. Records include proposals and superseded decisions. The commits include both human and agent work. These numbers cannot tell us how much time agents saved.

I also checked the local Kimi invocation log for December 1–26. Of 170 entries, 44 recorded a response, 69 hit a quota, 32 reported authentication problems, and 25 reported other failures. The same diff could appear several times. The log cannot establish how many distinct tasks received a review or how many findings held up. Comparing responses for this period with PRs across the entire history would mix different populations.

## What changed our rules

**The agent never saw the end of the instructions.** In a new session, the text stopped halfway through the merge rules. The next section on languages was missing. We moved task-specific instructions into separate guides, kept the conditions for reading them, and introduced a [size check](../harness/commands.md). We also check what reaches a fresh session. Staying within budget alone cannot prove the client delivered the entire file.

**One task took 20 rounds of code review and 14 more for documentation.** The task log records the counts. Individual rounds may have helped. Now, before a fifth pass we ask whether we're seeing the same issue again, a new regression, or a new requirement. [How to investigate](../harness/review.md#before-round-five).

**A preview accepted input that execution rejected.** A required field held a null value. Checks on each component missed the disagreement. We added an end-to-end run with the same data to our [acceptance checklist](../harness/done/SKILL.md). When we recorded the incident, the new procedure had yet to demonstrate a fix for that defect.

**Build verification started after the release tag was published.** Looking at the release dependencies revealed that users could get the build before the checks failed. We changed the [release order](../harness/workflow.md#releasing-a-build). We now test the candidate first and verify the identity of the published artifact.

**A review script changed while it was running.** An in-flight review lost its result. We now write the new version alongside the original and replace the file atomically. In an isolated experiment the running command finished under the old rules. The next invocation picked up the new version. Both log entries survived.

## Counting method

The [counting script](../tools/scale.py) runs locally. We used the local main branch of the wiki and the locally available remote main snapshots of the three other repositories. Uncommitted pages and work branches were excluded. We read the review log separately from disk. The owner retains the private repository names and revisions.

To calculate a snapshot of your own, run this from the root of the kit.

```sh
python3 -I tools/scale.py --wiki ../project-wiki main \
  --repo ../app origin/main --repo ../docs origin/main \
  --repo ../template origin/main --history ../local/reviews.md
```

Substitute available branches or pinned revisions. Use one full clone per repository. We count reachable non-merge commits and then distinct PR numbers in first-parent merge subjects matching `Merge pull request #123` within each repository. Squashes, rebases, and nonstandard subjects can escape that count. Pages come from the Git tree. Closed questions carry `status: closed` in the header. The counter also recognizes the original Russian label.

Omit `--history` if you have no review log. A typical entry starts with `## 2026-12-10 11:05 project branch (base) — OK`. Recognized statuses are `OK`, `LIMIT`, `AUTH`, and `FAIL`. Inspect the summary before publishing it. Raw logs may contain internal details.
