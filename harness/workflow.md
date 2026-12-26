# What survives between sessions

I keep a separate project wiki in Git. I start with its overview and index. When I finish, I leave the tested revision and next action there. See the [example wiki and agent instructions](https://github.com/paveler/my-ai-dev-process/tree/main/examples/project-wiki).

## Where to find each fact

| Question | Source |
|---|---|
| What did we promise? | Original task, spec, and acceptance criteria |
| What happens today? | Running version, code, and tests |
| Why choose this option? | Decision record with alternatives |
| What has been checked? | Command, result, and revision |
| What do users need to know? | Documentation of available behavior |
| Why did a mistake recur? | Process issue record |

A useful handoff gives the next session a goal, active decisions, branch and commit, last verified result, and open question. This lets the next agent resume without reading a long conversation.

When code and documentation disagree, reproduce the behavior. If it breaks a promise, fix the code. If the owner changed the promise, update the document, tests, and agent guidance together.

## Parallel tasks

Use one branch and worktree per task. This example assumes you've fetched the base branch.

```sh
git worktree add -b feature/express ../order-express origin/main
cd ../order-express
git status --short --branch
```

Other sessions may have separate servers, ports, databases, and uncommitted files. Confirm the directory and database before writing. Keep real orders out of tests.

Test the final branch and the result of merging with the latest base. One branch might change the threshold while another adds express. Both could pass separately. After combining them, check both rates at the **new** threshold.

After merging, look for unsaved files including ignored ones. From the main directory, remove a clean worktree you own with `git worktree remove ../order-express`. Preserve unfamiliar changes. [Full parallel workflow](parallel.md).

## Acceptance

Verify the outcome where users experience it. If pricing changes, compute the price, create the order, and read back the saved cost. If invoicing is asynchronous, wait for the invoice and compare the amount. An HTTP success code alone cannot establish the correct charge.

For a website or editor, agree on the screen states to inspect. For a CLI, check the exit code, output, and resulting files. Flag checks requiring a personal device or the owner's access.

## Releasing a build

1. Agree on the environment, user impact, and recovery plan. Is the data migration reversible?
2. Build the candidate once. Record its content identifier, such as a container digest or archive checksum.
3. Verify startup, version, and a critical scenario on that candidate. For multi-platform images test each supported platform.
4. Only after checks pass, apply release tags to the tested candidate. Verify that the content identifier stayed the same and no concurrent release moved the tag.
5. After deployment, confirm the target version and repeat the critical scenario. If publication only partly succeeded, pause further releases and identify which versions users can actually access.

Rolling back a binary requires a compatible data schema. Prepare recovery before migration. This kit does not manage infrastructure.
