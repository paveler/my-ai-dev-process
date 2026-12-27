# Working agreements

Check Git status and read the closest applicable project instructions first. Preserve other people's work. Commit only your own changes. Keep source code, diffs, and logs inside approved environments.

## Project wiki

If the workspace designates a wiki, start with its AGENTS.md, overview, index, and recent relevant log entries. Compare the request with the spec, decisions, and open questions. Verify implementation claims against the code. Preserve sources, update affected pages, and log the tested revision, outcome, and next step. Keep private wiki links out of public code.

Use a sample wiki only for tasks involving the example. Its fictional requirements do not govern the tools themselves.

## Before coding

For new behavior, read [the specification workflow](harness/process.md). Arrange an independent review of the draft and boundary cases. Record the owner's decision and agreed scope before implementation. For concurrent sessions, read [isolation rules](harness/parallel.md).

1. Identify the user, action, and observable result. Extract testable conditions from the request and define the scope.
2. Check existing behavior. For a new mechanism, explain what you can reuse, omit, or remove. Record a [decision](harness/templates/decision.md) if the choice will outlive the task.
3. Ask only when the answer affects behavior, reversibility, or authorization. Handle technical details within the agreed scope.

For architecture or repeated fixes, start a [review cycle](harness/cycle.md) before the first pass. Pin scope and invariants, exercise decision tables, and use a second family early for complex changes. Review fixes as deltas. Require a fresh final review. Record the evidence for checkpoints after 2, 3, 4 and 6 reports with findings.

## Implementation

- Reproduce a bug with an automated test on the old code. Build or environment failures do not count. Record the command and why the test failed.
- Fix the code and rerun the same command with unchanged expectations. Keep the regression test.
- When requirements change, identify the decision maker and the obsolete expectation. Add a `Test-change: path — reason` line to a commit message for each affected file in its last edit or a descendant commit.
- Run the project checks. Document visible changes. Use synthetic data.

## Before handoff

Open the [definition of done](harness/done/SKILL.md). Apply every row relevant to the diff. For contract changes, check the implementation, documentation, agent guidance, and wiki together. Sending material to Kimi with `--kimi` requires permission for external processing.

1. Compare the final diff with the original request. Run `python3 -I harness/run.py check <base>` for the branch. For acceptance include the [required cases and review evidence](harness/commands.md#acceptance-evidence) pinned by the owner. Before committing, run `python3 -I harness/run.py budget --staged`.
2. Where permitted, arrange [independent review](harness/review.md) of changes to behavior, data, or multiple components. Reproduce findings. Fix confirmed issues and explain rejections. Check the final revision. State when review was unavailable.
3. Walk through the original scenario. Read back changed records. For a prohibited action, verify rejection and absence of side effects. Report each promise, check, observation, and remaining gap.
4. Release only when requested. Use an immutable identifier for the tested build and verify the deployed version. Remove only temporary resources you created.
5. If the process failed or a mistake recurred, record it in the [issue register](harness/templates/process-issues.md). Check why the process missed it before adding instructions.
