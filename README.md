# How I build software with AI agents

As the product owner, I decide what the software should do and whether to accept the result. I give the coding agent the freedom to design, implement, and test the change. **How do I know the agent delivered what we agreed on, especially when it wrote the tests too?**

The **project wiki** is where we make that agreement explicit. We turn the request into a spec with examples I can approve before coding starts. The wiki lives in its own Git repository, so the coding agent, the reviewer, and the acceptance runner can all work from the same approved revision.

This repo contains the **development harness** I use around that wiki. The instructions guide the agent through implementation and testing. The tools flag weakened tests, prepare the diff for independent review, and run the approved examples against the candidate code. The agent records the results and remaining gaps in the wiki. That’s what I use to make the acceptance decision.

[![The project wiki connects the product owner, coding agent, independent reviewer and automated checks. They share the spec, design decisions and evidence.](assets/workflow.svg)](assets/workflow.svg)

[Explore the wiki](examples/project-wiki/) · [Read the agent instructions](AGENTS.md) · [Review cycle](#review-must-converge) · [Run the demo](#demo--when-passing-tests-hide-a-bug) · [Engineering practices](#engineering-practices-in-action) · [Adopt the workflow](#adopt-the-parts-you-need)

## Principles

### Agree on behavior before choosing an implementation

The agent starts by comparing my request with the code, the documentation, and earlier decisions. When they disagree, it brings me a concrete example where the choice changes what a user sees. My answer goes into the wiki with the reasoning, the limits of the change, and the behavior we need to preserve.

This is how I use **spec-driven development** and **acceptance test-driven development (ATDD)** together. The spec explains the rule. The examples give us a way to test it. The [acceptance runner](harness/commands.md#acceptance-evidence) reads those examples from the revision I approved. The agent can fix a test, but changing what counts as success requires a new owner decision.

### Give a capable agent room to work

I assume a **frontier model** can explore an unfamiliar codebase, plan the work, choose tools, and verify the result. I keep the instructions short and give the agent access to the project history. I have little use for a long chain of prompts or a separate role for every step.

The agent still owes me evidence. For a bug fix, it has to reproduce the failure on the old code and pass the same test with unchanged expectations after the fix. For a change that writes data, it has to read the data back and show what was saved.

### Ask another model to challenge the implementation

A model can misread a requirement and make the same mistake in the code and the test. I give a fresh reviewer the original requirement, the approved examples, and the diff. I prefer a **different model family**. Models from one family can catch each other’s mistakes and still share blind spots.

I currently use Codex to implement and Kimi to review. For complex designs, I bring in Grok early to look for counterexamples. The process works with [other reviewers](harness/commands.md#review-evidence) too. The wiki, tests, and acceptance criteria stay with the project.

### Review must converge

One task took [20 rounds of code review and 14 more for documentation](examples/field-notes.md). Now, if a finding keeps coming back, I ask for a failing test. If a proposed fix expands the scope, I decide whether it belongs in this task. When reviewers disagree, we try a different experiment.

For a small change, a single independent review can be enough. For larger changes I use the same [review cycle](harness/cycle.md) twice, once for the draft spec and again for the implementation.

[![Start with a full review. Resolve findings, get a second model family’s view once for complex work, and check fixes as deltas. A fresh final review either returns findings or sends the result to the owner.](assets/review-cycle.svg)](assets/review-cycle.svg)

After the first pass (`full`), the author checks each finding. On complex work, a different model family gets the current patch and agreed cases without seeing earlier verdicts (`cross`). When we fix something, the reviewer gets the changes and our decisions on previous findings (`delta`). The final reviewer starts fresh with the complete change (`final`).

Only reports with findings count toward the [checkpoints](harness/cycle.md#when-the-review-stalls). We track calls, tokens and confirmed defects to see what each pass costs and what it catches. A round count can trigger a change of approach. It can never clear a blocker.

### Check what the user actually gets

I walk through the user scenario and compare it with the evidence in the wiki. The agent records the code revision, the cases that ran, the observed results, and anything still untested. A passing suite can leave part of the agreement unchecked. Here’s what that looks like in practice.

## One task, from request to acceptance

In the [example wiki](examples/project-wiki/), a store owner [asks for express shipping](examples/project-wiki/raw/briefs/2026-12-24-express.md) and wants standard rates to stay the same. The agent finds a contradiction. The help page says standard shipping is free **over** 3,000 RUB. The code makes it free **at** 3,000 RUB.

The agent [asks the owner](examples/project-wiki/wiki/questions/0001-boundary.md) what a customer with a 3,000 RUB order should pay. The [answer](examples/project-wiki/raw/answers/2026-12-25-boundary.md) is zero. The agent records [why the threshold includes equality](examples/project-wiki/wiki/decisions/0001-boundary.md) and turns the decision into [six examples](examples/project-wiki/wiki/spec/pricing.md).

Here’s what the [acceptance page](examples/project-wiki/wiki/stages/01-pricing.md) shows after the [demo run](examples/project-wiki/wiki/facts/pricing.md).

| Order total | Standard shipping | Express shipping |
|---|---|---|
| 2,999 RUB | 300 RUB, verified | 500 RUB expected, **untested** |
| 3,000 RUB | Free, verified | 500 RUB, verified |
| 3,001 RUB | Free, verified | 500 RUB expected, **untested** |

All the tests passed. **Only four of the six agreed cases ran.** The owner can see why acceptance is still open, and the next agent knows exactly which checks to add.

## Demo — when passing tests hide a bug

The same demo shows another way a test suite can go green. Earlier in the task, the new function charges 300 RUB on an order that [qualifies for free shipping](examples/project-wiki/raw/answers/2026-12-25-boundary.md). A test fails. The agent changes the expected price.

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

## Engineering practices in action

The [pricing table](examples/project-wiki/wiki/spec/pricing.md) does three jobs. It defines the feature, makes the disputed boundary concrete, and supplies the expected prices for a test that runs in CI.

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

## How a new session picks up the work

The [wiki instructions](examples/project-wiki/AGENTS.md) tell the agent how to recover the state of a task. Try opening the [example project](examples/project-wiki/) in a fresh agent session. Give it just this prompt.

> Read AGENTS.md and the wiki. What's left before I can accept this task? List the untested cases and show me your sources. Leave the files unchanged.

The [overview](examples/project-wiki/wiki/overview.md) gives the agent a starting point. The [index](examples/project-wiki/wiki/index.md) leads to the relevant specs and decisions. The [log](examples/project-wiki/wiki/log.md) shows what changed since the last session. Before relying on an old observation, the agent checks the cited revision against the current code.

On the [project where I developed this workflow](examples/field-notes.md), the wiki grew to 774 pages, including 331 decision records and 139 questions for the owner. Most tasks need only a handful of those pages.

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

**Repeated reviews.** A [review cycle](harness/cycle.md) keeps findings and decisions across sessions. It checks a [decision table](examples/review/brief.json) before a complex review. Follow-ups include the changes since the last pass and the decisions on previous findings. Persistent issues require a change of approach. A partial review cannot satisfy the final check.

## Exercises for a team

- **[Migrate a legacy system](examples/migration/)**. Compare responses and persisted data. The example bug only appears when you read the order back.
- **[Evaluate an instruction change](examples/eval/)**. Give two fresh sessions the same task. Compare accuracy, time, and token use with a scoring script and synthetic data.
- **[Check for private terms](harness/public.md)**. Install a local Git hook in a disposable clone and try to commit an internal name.
- **[Investigate a recurring mistake](harness/templates/process-issues.md)**. Record the cause, change the process, and check whether it helped the next time.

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
- Manual reviews count when you log them with `round`. A managed [review cycle](harness/cycle.md) tracks its own attempts and decisions outside the repository. Export the independent verdict separately.
- The budget checks regular `AGENTS.md` files in Git. Client preferences, symlinks, and instruction overrides are outside its scope.
- Checks run locally by default. **`review … --kimi` sends review material to an external model** through Kimi Code CLI. A managed cycle includes the brief and cases, plus prior decisions for a delta. Inspect [what gets sent](harness/review.md#run-a-review-from-the-terminal) and confirm that your team permits it first.

[Project memory and releases](harness/workflow.md) · [Command reference](harness/commands.md) · [Tests](tests/)
