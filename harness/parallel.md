# Running two sessions at once

One session changes pricing and another changes checkout. Both start from one revision. Before work begins, agree on who owns shared files, servers, and data. Record the agreement in a shared task or wiki.

| Session | Branch and directory | Port | Test database | Scope |
|---|---|---|---|---|
| A | `price`, `../work-price` | 9101 | `test_price` | Calculation, tests, API |
| B | `form`, `../work-form` | 9102 | `test_form` | Checkout form, translations |

Ports and databases are examples. Verify availability and isolation. Give each agent a separate build directory, temporary files, and server process. Disable real notifications and payments in test environments. Agree on API fields before parallel implementation.

## Start from the main repository

```sh
git fetch origin main
git worktree list
git worktree add -b price ../work-price origin/main
git worktree add -b form ../work-form origin/main
```

Open two chats. Give each its directory, task, permitted scope, wiki path, and synchronization point. At startup check `pwd`, `git status -sb`, the test database address without credentials, and server revision. If a resource is taken, stop your own launch and choose another. Leave other processes running.

## Share the wiki

A maintains the contract page and B maintains the form page. Both link to the same decision. Allocate distinct numbers to new decisions. Reread the latest text before editing. Inspect `git diff` and `git diff --cached` for the shared index and log. A path-based commit takes every change in that file. When edits overlap, use separate wiki branches or assign one owner to integrate them. Never reset a shared index.

## After the first branch merges

Retest the second branch combined with the current base. Both branches can pass independently while the new form still sends an obsolete field name. Inspect the final request and stored price. To test locally, create a third disposable worktree from the main directory.

```sh
git fetch origin main
git worktree add --detach ../work-integration origin/main
git -C ../work-integration merge --no-commit --no-ff form
```

Stop on conflicts and agree on a resolution. Use a separate environment here too. Record both commit IDs and the test outcome. If either revision changes, the earlier test no longer covers the combined result.

## Clean up

Log each resource's path, owner, date, server PID, and temporary resource names. Before stopping your server, verify its command and working directory. Use the test environment's own tools to remove your temporary databases. Inspect `git status --ignored --short` inside the integration worktree. If your trial merge remains open and nobody has made manual edits since, run `git merge --abort` there. From the main directory remove the clean worktree with `git worktree remove ../work-integration`.

Remove task worktrees after merge or explicit abandonment. When disk space runs low, identify large build directories and check ownership and active locks. File age alone cannot establish that a process has stopped. Start automated cleanup with a candidate report and compare it to the list of active tasks.
