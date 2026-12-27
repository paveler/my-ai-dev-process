---
name: done
description: Check a task before handoff, select checks by change type, and report observed results.
---

# Definition of done

Read this before final verification. Identify applicable rows during planning. Take build commands, supported languages, and test environments from the project instructions.

## 1. Establish scope

For [review cycles](../cycle.md), inspect unresolved IDs, scope decisions, checkpoint evidence and actual family selection. Verify a clean full final report against the current commit. Include usage data and missing counts in the handoff.

Identify the current branch, base, revision, and state of every affected repository. Read the original request, active decisions, and acceptance criteria. Compare them with the final diff and uncommitted files. Exclude other people's work. If a requirement changed meaning, ask the owner for the missing decision.

Use [the approved case runner](../commands.md#acceptance-evidence) for executable criteria. Verify that every required target ran on the stated revision. For behavior changes require a trusted [final review artifact](../commands.md#review-evidence) or report the missing review explicitly. After changing instructions run the [fresh-session exercise](../commands.md#fresh-session).

## 2. Apply every relevant check

| Change | Verification | Evidence to report |
|---|---|---|
| Any code | Build, static analysis, project tests, branch checks against the current base | Commands, revision, results, and skips |
| Bug fix | Reproduce the failure on the old code and pass the same test with unchanged expectations after the fix | Command, failure cause, and both outcomes |
| Visible behavior | Follow the actual user workflow with synthetic data. Include a negative case. | Promise, observation, and remaining gaps |
| Data, permissions, import | Read back the result after success. Confirm no changes after rejection. Compare old and new results for migrations. | Before and after state, access boundaries, and recovery conditions |
| UI or copy | Check project locales, error and loading states, accessibility, and target screen sizes | Observations and anything left for a human |
| Public contract | Follow the synchronization table below. Run the published example. | Revision of each changed artifact |
| Decision or new requirement | Locate approval, check spec review, alternatives, and stage boundaries | Decision link in the private report |
| Agent instructions | Check size and run a task in a fresh session. Compare behavior changes on identical tasks. | Results, failures, and resource usage |
| Release | Check authorization, tested candidate, verification result, deployed version, and recovery plan | Tested and deployed artifact IDs |

## 3. Keep knowledge in sync

Suppose the API changes its date format.

| Location | What to verify |
|---|---|
| Specification | Effective date and treatment of old requests |
| Code and tests | Valid date, invalid date, compatibility, and stored value |
| Documentation and help | Sample request and response in all supported languages, changelog |
| Agent guidance | Tool description, schema, and guide. Inspect a request produced in a fresh session. |
| Wiki | Code and documentation revisions, test outcome, and status of each criterion |

Editing a page does not update tool instructions automatically. Inspect the schema and guidance the agent actually receives. For multiple repositories, record each revision and flag pending publication.

## 4. Before merging

- Inspect changed test expectations and verify explanations against requirements. Arrange independent review of behavior and the final diff when permitted. Disclose unavailable checks and recheck fixes.
- Inspect the index and commit message for internal material. Run `python3 -I harness/run.py budget --staged` before committing. For the committed branch run `python3 -I harness/run.py check origin/main` with the appropriate base.
- Test the combined result against the current base. Match checks to the correct commit. If the code or base changes, repeat affected checks. Identify open blockers and unmet acceptance criteria.
- Record revisions, status, open questions, and next steps in the wiki. Remove only your temporary resources. Leave unfinished worktrees with their owners.

## 5. Report

| Promise | Revision and action | Observation | Verdict |
|---|---|---|---|
| A rejected request creates no order | Build X, invalid date, then list orders | HTTP 400, list unchanged | Verified |

Include relevant limitations, review results, and the next action. Distinguish verified, mismatch, untested, and inapplicable. A few lines are enough for a small change.
