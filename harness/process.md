# From request to implementation

When someone asks to “keep everything working as before,” we already have three sources to check. The owner's words, published documentation, and the running version may all disagree. I start with a short investigation.

## Workspace layout

```text
work/
├── AGENTS.md          workspace map, permissions, and shared rules
├── project-wiki/      private Git repository for sources, decisions, and specs
│   └── AGENTS.md      wiki maintenance instructions
├── app/               product repository with its own commands and rules
│   ├── AGENTS.md
│   └── harness/       local tools and task guides
├── docs/              user documentation repository
└── previous/          legacy system, read-only
```

A small project can start with code and a wiki. If documentation lives alongside the code, one commit can cover both. Give one person responsibility for verifying the result of each task.

**Building context.** Open the parent directory and identify where to work. Keep the workspace map, prohibitions, and conditions for reading additional guides at the root. Put build commands, checks, and invariants in the code directory. The wiki holds the overview, index, and history. Open detailed procedures when needed. In a new session, check that the agent found the right file and can restate its final constraint. A byte budget alone cannot establish this.

| Situation | What to open |
|---|---|
| New task | Wiki overview, current stage, relevant requirements, decisions, and open questions |
| Preserve existing behavior | [Legacy investigation guide](https://github.com/paveler/my-ai-dev-process/tree/main/examples/migration) and compatibility matrix |
| Another session is working | [Parallel work rules](parallel.md) |
| Disputed decision or completed diff | [Independent review guide](review.md) |
| Preparing a handoff | [Definition of done](done/SKILL.md) |

If the agent cannot access a sibling repository, it reports the missing source. Keep private materials out of public folders even when that would make them easier to reach.

## Who decides?

| Situation | Agent's responsibility | Owner's involvement |
|---|---|---|
| Within agreed behavior | Choose implementation, write tests, fix issues, and verify | Accept against the original criteria |
| Bug in an unambiguous rule | Reproduce, fix, and rerun | Resolve any impact on other promised behavior |
| Sources predict different outcomes | Show one input, alternatives, and consequences. Open a question. | Choose the rule while independent work continues |
| New mechanism | Identify what to retain, remove, or skip. Record the decision. | Approve changes to architectural constraints or product commitments |
| Irreversible migration, external access, spending, or release | Prepare execution, verification, and recovery plans. Check authority. | Authorize the action if permission is outstanding |

An accepted decision carries over to the next chat. Cite its revision and check for a successor. If the requirement changes, seek agreement on that change.

## Reviewing a spec before coding

For a substantial spec, start a [review cycle](cycle.md) with the agreed boundaries, reuse, invariants and executable cases before the first pass.

**1. Draft.** “Standard shipping is free over 3,000 RUB. Keep the existing rate.” The agent finds `>=` in the old function. Before coding, it adds that observation, the source, and testable examples to the spec diff. A ticket number and link alone give an independent reader too little context.

**2. Independent review.** Commit the draft on a separate wiki branch. Run the neighboring project's tool from the wiki root. Substitute your base for `origin/main`.

```sh
python3 -I ../app/harness/run.py review origin/main --spec --path wiki/spec/pricing.md
```

The default command prints a prompt and selected diff. Give the reviewer this material without the author's conversation. Use the [explicit Kimi option](review.md#run-a-review-from-the-terminal) only when sharing is allowed. A colleague can review restricted material in your environment.

**3. Counterexample.** At 3,000 RUB the two rules give different prices. The owner answers one question about the boundary. The [sample wiki](https://github.com/paveler/my-ai-dev-process/blob/main/examples/project-wiki/wiki/questions/0001-boundary.md) records the answer, source, and [decision](https://github.com/paveler/my-ai-dev-process/blob/main/examples/project-wiki/wiki/decisions/0001-boundary.md). The author updates the condition and resubmits the changed section for review.

**4. Approval.** The owner confirms a revision that defines inputs, outcomes, failures, scope, and verification. Implement the agreed part of the current stage. The [coupon question](https://github.com/paveler/my-ai-dev-process/blob/main/examples/project-wiki/wiki/questions/0002-coupons.md) stays open. Leave discounts for later. For already approved behavior, cite the active decision.

**5. After implementation.** Another agent checks the final branch. The author reproduces findings, fixes confirmed issues, and presents the updated revision. Then the author compares the entire user journey with the promise. In the [example](https://github.com/paveler/my-ai-dev-process/blob/main/examples/project-wiki/wiki/stages/01-pricing.md), every test passes while two cases remain untested.
