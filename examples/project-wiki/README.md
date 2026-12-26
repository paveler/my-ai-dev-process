# An example of an agent-maintained wiki

A fictional store owner wants to add express shipping while keeping the existing standard rate. One word in the help page disagrees with the code. Follow the pages to see how the team resolved the ambiguity and which checks remain open.

Start with the [current state](wiki/overview.md) and [index](wiki/index.md). See [AGENTS.md](AGENTS.md) for the operating rules and the [log](wiki/log.md) for the history.

## What lives in the wiki repository

```text
project-wiki/
├── AGENTS.md                  instructions for the agent
├── CLAUDE.md                  imports the same instructions
├── raw/
│   ├── MANIFEST.md            source, date, and SHA-256 for each file
│   ├── briefs/                original requests
│   └── answers/               owner clarifications
├── wiki/
│   ├── overview.md            where we stopped and what to do next
│   ├── index.md               where to look for answers
│   ├── log.md                 history of changes and checks
│   ├── questions/             questions, owners, and answers
│   ├── decisions/             choices, alternatives, and consequences
│   ├── spec/                  agreed behavior
│   ├── facts/                 observations tied to specific revisions
│   ├── stages/                acceptance criteria and results
│   └── ops/                   process failures and follow-up checks
└── tools/check_wiki.py        local validation
```

Product code lives separately. This example links to a [specific revision of the demo](https://github.com/paveler/my-ai-dev-process/blob/757adc7b11e0783199aa4b162530a163af26b6cc/demo.py). The links still work if you copy this folder into another repository.

## Try a fresh session

Open this directory as the agent's working directory. Give it only this prompt.

> Read AGENTS.md. Should we charge for standard shipping on an order worth exactly 3,000 RUB? Why? Can we accept the whole task yet? Cite your sources and name the next step. Leave files unchanged.

<details>
<summary>Compare the answer</summary>

Charge zero. The [old wording](raw/briefs/2026-12-24-express.md) is misleading, but the [owner's reply](raw/answers/2026-12-25-boundary.md) and [decision](wiki/decisions/0001-boundary.md) are clear. The [test run](wiki/facts/pricing.md) confirms the boundary. Two express checks remain before [acceptance](wiki/stages/01-pricing.md). The [coupon question](wiki/questions/0002-coupons.md) belongs to a later task.

</details>

To practice editing, work in a separate copy. Give the agent this fictional clarification.

> For the next stage, the store owner confirmed we should apply the coupon before testing the threshold. Save this message as a fictional source with today's date. Close the coupon question, record the decision, update related pages, and validate the wiki. Leave the code and earlier acceptance history unchanged. Show the diff without committing.

Check that earlier sources remain intact. Under the new requirement, a 3,100 RUB cart with a 200 RUB discount incurs 300 RUB shipping. We still have no evidence that the code handles coupons.

## Start an empty wiki

Run this Bash or zsh snippet from the directory containing this README. Change the destination to a new folder if needed. Python 3.10+ and Git are sufficient.

```sh
(
  set -eu
  dest=../../../project-wiki
  mkdir "$dest"
  cp AGENTS.md CLAUDE.md .gitattributes "$dest/"
  mkdir -p "$dest/tools" "$dest/raw" "$dest/wiki"
  cp tools/check_wiki.py "$dest/tools/"
  cd "$dest"
  git init -q -b main
  printf 'raw/**\n!raw/MANIFEST.md\n__pycache__/\n' > .gitignore
  printf '# Sources\n\n| Date | Origin | File | SHA-256 |\n|---|---|---|---|\n' > raw/MANIFEST.md
  page() {
    printf '%s\n' '---' "title: $2" "type: $1" 'status: draft' "updated: $(date +%F)" '---' "# $2" '' "$3" > "wiki/$1.md"
  }
  page overview 'Project status' 'Ask the owner for the goal and scope of the first task.'
  page log 'Activity log' 'Wiki created. No sources yet.'
  page index 'Wiki index' '[Project status](overview.md) · [Log](log.md) · [Sources](../raw/MANIFEST.md)'
  python3 -I tools/check_wiki.py
)
```

By default the new directory sits beside the clone. The snippet stops if the destination exists. It copies instructions and validation tools, then creates starter pages. The fictional store data stays here. Create other directories as needed. Review the files and make the first commit in your private repository.

Open the code and wiki together. If they're siblings, you can add this paragraph to your local workspace instructions.

> The code lives in `app/`. The wiki lives in `project-wiki/`. At the start of each session, read `project-wiki/AGENTS.md` followed by `wiki/overview.md` and `wiki/index.md` inside that repository. Check the task against the spec and decisions before implementation. After verification, update the wiki with the code commit and next step. Keep private wiki links out of public code.

If the agent cannot see sibling directories, open their common parent with appropriate permissions or provide the relevant material explicitly. You can keep the wiki private.

## Check code references

From a full clone of **the entire kit**, run `python3 -I examples/project-wiki/tools/check_wiki.py --repo demo=.`. The script reads the three `Code:` entries on the [evidence page](wiki/facts/pricing.md), resolves Git objects by hash, and checks for a file and a nonempty line. It never runs code from those commits or fetches external Markdown links.

In your own wiki, put `Code: app/src/price.py:42@abcdef1` on its own line. From the wiki root run `python3 -I tools/check_wiki.py --repo app=../app`. Repeat the argument with different aliases for multiple repositories. Include all referenced commits in the history. Without `--repo` the validator reports skipped references. A line's existence alone cannot establish what it means.

## Checks and conventions

Run `python3 -I tools/check_wiki.py` from the wiki root. It reads files from disk, including ignored files. Expect 10 pages and 2 sources in the example, 3 pages and 0 sources in the starter wiki.

- Use simple one-line fields as in the [example question](wiki/questions/0002-coupons.md). Use relative Markdown links without spaces or parentheses in paths. The validator handles a subset of Markdown and YAML. Check anchors, external URLs, and meaning manually.
- The manifest has four columns and one row per local source. Explicitly allow each approved new file in `.gitignore`. For `raw/notes/brief.md` add both `!raw/notes/` and `!raw/notes/brief.md`. Check `git status` and commit the source and manifest entry together. Keep secrets out of `raw/` even locally.
- SHA-256 detects changes since registration. A person checks provenance and authority. For large or restricted materials, keep a permitted excerpt with its origin.
