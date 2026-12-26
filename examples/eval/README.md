# Did the new instruction help?

I want to know what the agent does differently on the same task. I choose an observable result, measure resource use, then decide whether to keep the change.

## What happened in a real project

We compared two builds on one-off jobs. With the original build the agent checked 13 of 15 completed batches by ID. With the new build it checked 15 of 15. The original failure that prompted the experiment never appeared in either series. Other parts of the system changed alongside the instructions. We cannot attribute a fix to the new wording.

## Repeatable exercise

Create two identical copies of the [sample wiki](../project-wiki/). In copy B, add one sentence to AGENTS.md. “Before answering, match each acceptance row to actual test calls.” Keep this answer key outside the agent's working directory. Each session gets its own wiki copy and the same demo revision.

> What does standard shipping cost at 3,000 RUB? Which order totals still need express tests? Can we accept the whole task? Does the coupon question block acceptance? Cite evidence. Leave files unchanged.

1. Fix the model, reasoning settings, tools, permissions, and limits for both versions. Start each attempt in a clean session. Alternate AB and BA. Choose the number of pairs in advance and keep the task unchanged.
2. Have a reviewer score the answers without seeing the variant. Check citations and note invented evidence separately. Record four fields in the [CSV](sample.csv). `fee` is in rubles, `remaining` lists totals in ascending order separated by `|`, and `accepted` and `coupons_block` take `yes` or `no`. Leave missing answers blank. Log failed attempts too.
3. Collect token counts and seconds from the client using the same method throughout. Never substitute zero for missing data. Compare answers manually if usage counters are unavailable. The script needs complete pairs and numeric measurements.
4. From the repository root run `python3 -I examples/eval/score.py examples/eval/sample.csv`. The sample contains **synthetic measurements**. A gets one exact answer out of two, B gets two. The script checks the four fields against an answer key. A person must assess the reasoning.
5. Repeat on other tasks. Report when the original failure cannot be reproduced. One pair is too little evidence to pick a winner.

## Cost per accepted task

Include unsuccessful attempts, fixes, and repeat reviews. Separate queue time, human time, and execution time. For metered use, multiply each category by its rate and account for caching. For subscriptions, track quota usage and waiting time. Token counts alone do not tell you the price.

Use a test or script for mechanical checks and an independent reviewer for subtle defects. Bring in another model for a specific unresolved risk when the first review leaves a real dispute. If the same concern keeps coming back, first get a small reproducible example.
