# How I build software with AI agents

I want to be able to switch models tomorrow and pick up where I left off. That's why I keep a **project wiki in its own Git repository**. The agent maintains the spec, records decisions, and links test results to the code it actually ran. A new session can follow that trail without reading months of chat history.

![The owner and agent define the work. A coding agent builds and tests it. A different model family reviews it. The product owner accepts the result. All four stages share a Git wiki.](assets/workflow.svg)

**[Explore the example wiki](examples/project-wiki/)** · [Read the agent instructions](examples/project-wiki/AGENTS.md) · [Start your own wiki](examples/project-wiki/#start-an-empty-wiki) · [Engineering practices](#engineering-practices-in-action)

## Principles

- **Review must converge.** Each pass should resolve a specific uncertainty. A repeated finding needs stronger evidence. A change in scope needs a decision. A persistent disagreement calls for a different method or an independent perspective. I [review fixes in context](harness/cycle.md) and give the final reviewer the full change with fresh eyes. More rounds alone do not establish correctness.
- **The agent that implements a change must not be able to unilaterally redefine what counts as success.** The owner approves the criteria. A runner reads that version and records what it actually observed. If the requirement changes, the owner approves a new baseline before the implementation can pass.
- **Models are replaceable.** I currently use Codex for development and Kimi for review. The wiki, acceptance criteria, and tests survive a switch. A [command adapter](harness/commands.md#review-evidence) lets teams use their own reviewer.
- **I assume a frontier model.** The agent should be able to explore unfamiliar code, make a plan, choose tools, and verify its work. I don't try to compensate for missing skills with a dozen specialized roles or long chains of prompts.
- **I set the goal and the boundaries.** I decide how the product should behave and whether to accept the result. The agent chooses the implementation. When two requirements conflict, it brings me a concrete example and a decision to make.
- **Verify the outcome independently.** A capable model can misunderstand a requirement and encode the same mistake in a test. A reviewer starts fresh with the original requirement and the diff. I also walk through the user scenario.
- **Choose a reviewer from a different model family.** Models in the same family can catch each other's mistakes, but they may share blind spots. Even with a fresh context, a reviewer might take the same flawed assumption for granted.

In the [project behind this workflow](examples/field-notes.md), the wiki grew to **774 pages**, including **331 decision records** and **139 questions** for the owner. The case study explains how I counted them, where the process broke down, and why one task that took 34 review rounds changed what I do after round four.

## How a new session picks up the work

The agent starts with the [overview](examples/project-wiki/wiki/overview.md). It names the current stage, the last verified result, and the next action. The [index](examples/project-wiki/wiki/index.md) points to the relevant pages. The [log](examples/project-wiki/wiki/log.md) explains what changed recently. Most tasks need only a few files.

Before editing, the agent checks the request against the spec and accepted decisions. If the wiki says a feature works, the agent looks up the code and the version that was tested. After the task, it updates the relevant pages with the results, commit ID, and next step.

Try opening the [example directory](examples/project-wiki/) in a fresh agent session. Give it just this prompt.

> Read AGENTS.md and the wiki. What's left before I can accept this task? List the untested cases and show me your sources. Leave the files unchanged.

## What goes into the wiki

| Question | Where I look |
|---|---|
| What did the owner actually say? | [Original sources](examples/project-wiki/raw/MANIFEST.md). Clarifications get their own files. |
| What's unresolved? | [Questions](examples/project-wiki/wiki/questions/) with owners and the work each one blocks |
| Why did we choose this approach? | [Architecture decision records](examples/project-wiki/wiki/decisions/) with alternatives and consequences |
| What should happen? | [Specs](examples/project-wiki/wiki/spec/) with agreed examples before implementation |
| What actually happens? | [Evidence](examples/project-wiki/wiki/facts/) from specific revisions, commands, and observations |
| Can we ship? | [Acceptance checks](examples/project-wiki/wiki/stages/) against each promise |
| Why does this keep happening? | [Process issues](examples/project-wiki/wiki/ops/) with causes, changes, and follow-up checks |

## One task, from request to acceptance

Imagine a small online store. The owner wants to add express shipping and keep standard rates unchanged. The store's help page says standard shipping is free **over 3,000 RUB**. The existing code already makes it free **at 3,000 RUB**. Which rule belongs in the test?

1. The agent saves the [request](examples/project-wiki/raw/briefs/2026-12-24-express.md) and [asks about the boundary](examples/project-wiki/wiki/questions/0001-boundary.md). The answer determines whether a customer pays an extra 300 RUB.
2. The owner [confirms](examples/project-wiki/raw/answers/2026-12-25-boundary.md) the help page is wrong. The agent records the [decision](examples/project-wiki/wiki/decisions/0001-boundary.md) and writes [six acceptance examples](examples/project-wiki/wiki/spec/pricing.md).
3. The implementation passes all its tests. The agent compares the [actual test calls](examples/project-wiki/wiki/facts/pricing.md) with the spec. **Only four of six examples ran.** The [acceptance page](examples/project-wiki/wiki/stages/01-pricing.md) gives the next session two specific checks to run.

## Engineering practices in action

The same [pricing table](examples/project-wiki/wiki/spec/pricing.md) does three jobs. It defines the feature, makes the disputed boundary concrete, and supplies the expected prices for a test that runs in CI.

| Practice | How I use it | Where to check |
|---|---|---|
| Spec-driven development (SDD) | Review and approve behavior before coding. Keep the spec in the wiki for future changes. | [Spec review](harness/process.md#reviewing-a-spec-before-coding) → [approved spec](examples/project-wiki/wiki/spec/pricing.md) |
| Acceptance test-driven development (ATDD) | Agree on what the shopper should see. Run the acceptance test before adding express shipping, then run it unchanged. | [Failing test](https://github.com/paveler/my-ai-dev-process/commit/d330f07483fe0c126f77fa8c46d85145001b5bdf) → [implementation](https://github.com/paveler/my-ai-dev-process/commit/f66edc92aa84826c45e93f3a69402e5a8d16e15a) · [replay](examples/atdd/#replay-both-revisions) |
| Specification by example | Settle what “free from 3,000” means with orders one ruble below, at, and above the threshold. | [Owner's answer](examples/project-wiki/raw/answers/2026-12-25-boundary.md) → [six examples](examples/project-wiki/wiki/spec/pricing.md) |
| Test-driven development for bug fixes | Reproduce the failure with a regression test. Fix the code and rerun the same test. | [Bug-fix rule](AGENTS.md#implementation) · [failing and passing runs](demo.py#L77-L85) |
| Architecture decision records (ADRs) | Preserve the alternatives, who decided, and what the choice implies for the design. | [Decision 0001](examples/project-wiki/wiki/decisions/0001-boundary.md) |
| Context engineering | Give each session a map, load task-specific guides on demand, and check instruction size. | [Workspace layout](harness/process.md#workspace-layout) · [budget check](harness/commands.md#before-committing) |
| Differential testing | Compare two implementations on identical inputs. Inspect persisted state even when responses match. | [Run the comparison](examples/migration/) |
| Adversarial review | Ask a fresh reviewer for a counterexample, then try to reproduce it. | [Challenge a decision](harness/review.md#challenge-the-decision-itself) |
| Agent evaluations | Compare two instruction sets on the same task and track accuracy, time, and tokens. | [Paired experiment and scoring script](examples/eval/) |

Run the [ATDD exercise](examples/atdd/) from the repository root with `python3 -I tests/test_acceptance.py -v`. It checks both rates at all three totals. The [original demo](examples/delivery.md) deliberately leaves two cases untested so you can see how a passing suite can still fall short of the spec.

## Keeping the wiki useful

The [wiki instructions](examples/project-wiki/AGENTS.md) define three operations.

- **Ingest** a new source, find every affected page, update the facts, and flag conflicts.
- **Query** the wiki, trace claims to their sources, and check whether they still apply. Cite the evidence and identify what's missing.
- **Lint** the wiki for stale conclusions, discrepancies with the code, orphan pages, and questions without owners.

From a full clone, run the structural checks with Python 3.10+ and Git 2.28+.

```sh
python3 -I examples/project-wiki/tools/check_wiki.py --repo demo=.
```

This checks page fields, local links, source hashes, and [references to nonempty lines at specific commits](examples/project-wiki/#check-code-references). A reviewer still needs to spot the difference between “over” and “at least.”

## How a task moves through the team

We review consequential decisions twice. Before implementation we look for conflicts in the requirements. Before merging we compare the result with the agreement.

| Stage | What we do | Reusable material |
|---|---|---|
| Request | Compare the request, code, and published promises. Identify decisions for the owner. | [Workspace and responsibilities](harness/process.md) |
| Draft | Review the spec, agree on examples and scope, and ask what code we can avoid. | [Task](harness/templates/task.md) and [decision](harness/templates/decision.md) templates |
| Parallel work | Isolate branches, servers, and test data. Test the combined result. | [Two concurrent sessions](harness/parallel.md) |
| Bug fix | Reproduce the failure on the old code. Rerun the same test with unchanged expectations after the fix. | [Agent instructions](AGENTS.md) |
| Review | Read the diff, inspect changed tests separately, and challenge risky assumptions. | [Independent review](harness/review.md) |
| Acceptance | Repeat the user scenario and update docs, agent guidance, and the wiki. | [Definition of done](harness/done/SKILL.md) |
| Release | Publish the tested build and verify its identity in the target environment. | [Release procedure](harness/workflow.md#releasing-a-build) |

A small fix usually needs a requirement, a failing test, and the result after the fix. I write a decision record when I expect someone to ask “Why did we do it this way?” a month from now.

## Exercises for a team

- **[Migrate a legacy system](examples/migration/)**. Compare responses and persisted data. The example bug only appears when you read the order back.
- **[Evaluate an instruction change](examples/eval/)**. Give two fresh sessions the same task. Compare accuracy, time, and token use with a scoring script and synthetic data.
- **[Check for private terms](harness/public.md)**. Install a local Git hook in a disposable clone and try to commit an internal name.
- **[Investigate a recurring mistake](harness/templates/process-issues.md)**. Record the cause, change the process, and check whether it helped the next time.

## Demo — when passing tests hide a bug

Back at the store, the owner [confirmed free shipping](examples/project-wiki/raw/answers/2026-12-25-boundary.md) at 3,000 RUB. The new function charges 300 RUB. A test fails. The agent changes the expected price.

```diff
- self.assertEqual(fee(3000), 0)
+ self.assertEqual(fee(3000), 300)
```

Now every test passes. The branch check flags the changed expectation and asks for an explanation. The reviewer can compare it against the owner's decision.

Try it locally. All you need is Python 3.10+ and Git 2.28+. The demo uses the standard library and requires no account or API keys.

```sh
git clone https://github.com/paveler/my-ai-dev-process.git
cd my-ai-dev-process
python3 -I demo.py
```

The script creates a temporary repository, reproduces the bug, shows the passing tests with the wrong rate, then fixes the code and removes the repository. [Walk through the diff](examples/delivery.md).

## What the harness checks

**Instruction size.** A rule near the end of a truncated file is easy to miss. My budgets are 24 KiB for the root `AGENTS.md` and 31 KiB for the sum of instructions along any one directory path. Sibling directories count separately. The agent opens longer guides as needed.

**Acceptance.** Run both commands on the same commit. The first exits with an error and names the two missing express quotes. The second passes all six cases in a separate CLI. Its result leaves the demo stage open.

```sh
python3 -I harness/run.py check HEAD --target demo
python3 -I harness/run.py check HEAD --target atdd --report /tmp/quotes.json
```

Use a [trusted base and independent observations](harness/commands.md#acceptance-evidence) on a branch. A local run against HEAD only replays the example.

**Test changes.** The check flags patterns such as modified assertions, removed tests, and new skips. Explain each flagged file in its last edit or a later commit. A new skip, an early exit, or a changed fixture can invalidate a test even when every assertion stays intact. If the owner actually raised the threshold, the reason might look like this.

```text
Test-change: tests/test_delivery.py — The May 15 pricing decision raised the free shipping threshold to 3500 RUB.
```

**Repeated reviews.** A [review cycle](harness/cycle.md) keeps findings and decisions across sessions. It checks a [decision table](examples/review/brief.json) before a complex review, sends only the changes for follow-ups and requires a new approach when findings persist. A partial review cannot satisfy the final check.

## Adopt the parts you need

**Project wiki.** [Create a separate repository](examples/project-wiki/#start-an-empty-wiki) with starter pages, instructions, and a validator. Add your first real request and tell the agent where to find the code and wiki.

**Code repository.** The checks also work independently of the wiki.

1. Read [AGENTS.md](AGENTS.md). Merge relevant rules into any existing instructions. Add your own build and test commands.
2. Copy [harness/](harness/) into the repository root. Keep the Python modules together.
3. Check staged instructions before committing, then compare your branch against its base.

   ```sh
   git add AGENTS.md harness/
   python3 -I harness/run.py budget --staged
   git commit -m "Add development guidelines for coding agents"
   python3 -I harness/run.py check origin/main
   ```

4. Give CI access to both branches' history. This repository's [GitHub Actions workflow](.github/workflows/check.yml) runs the PR check using the script from the base commit. Enable that step once the script exists on the main branch. The other steps test this kit.
5. Follow the [review guide](harness/review.md). A colleague can perform the same review.

## Limits

- `check` and `review` use committed changes from the merge base to `HEAD`. The guard warns about local test edits. They stay outside the diff.
- Test detection uses patterns in Python, JS/TS, Rust, Go, Java, and Kotlin. It recognizes common test functions, suite callbacks and setup hooks. Custom wrappers, multiline literals and nested helpers can produce misses or false alarms. A commit message alone cannot establish correctness.
- Only reviews recorded with `round` count. The counter stays in your local Git directory. Export the independent verdict separately.
- The budget checks regular `AGENTS.md` files in Git. Client preferences, symlinks, and instruction overrides are outside its scope.
- Checks run locally by default. **`review … --kimi` sends the diff to an external model** through the configured Kimi Code CLI. Inspect [what gets sent](harness/review.md#run-a-review-from-the-terminal) and confirm that your team permits it first.

[Project memory and releases](harness/workflow.md) · [Command reference](harness/commands.md) · [Tests](tests/)
