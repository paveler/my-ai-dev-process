# Keeping private terms out of public code

I keep a local list of internal names and paths for projects intended for publication. Before committing, Git runs the [commit-msg hook](hooks/commit-msg) and its [local check](public.py). It searches for literal terms without regard to case in new paths, added lines, and the commit message. It reads the Git index, so an unstaged edit cannot hide a match.

## Install in one clone

This check is opt-in. Use Bash or zsh from the root of a trusted clone that already contains `harness/`. Inspect the hook and script first. If you use `core.hooksPath` or already have a `commit-msg` hook, integrate `python3 -I harness/public.py "$1" || exit 1` into the existing handler using its own language. Preserve the current file.

```sh
(
  set -eu
  if git config --get core.hooksPath >/dev/null; then
    echo "core.hooksPath is already set"
    exit 1
  fi
  common=$(git rev-parse --git-common-dir)
  hook="$common/hooks/commit-msg"
  mkdir -p "$common/hooks"
  if [ -e "$hook" ] || [ -L "$hook" ]; then
    echo "A commit-msg hook already exists"
    exit 1
  fi
  if [ ! -e "$common/private-terms" ]; then
    (umask 077 && set -C && printf '%s\n' 'private.example.invalid' 'internal-project-example' > "$common/private-terms")
  fi
  cp -n harness/hooks/commit-msg "$hook"
  chmod +x "$hook"
)
```

Replace the example terms in `$(git rev-parse --git-common-dir)/private-terms` with local markers. Use one term per line. The check ignores blank lines and lines starting with `#`. Keep passwords and keys out of the list. Linked worktrees share the rules and hook. Repeat installation for each new clone.

In a disposable clone, create a file containing a sample marker, stage it, and try to commit. The hook should stop the commit and identify the kind of match without printing the marker. Remove the term and stage the file again. For an automated example run `python3 -I -m unittest discover -s tests -p test_tools.py` in the kit repository.

## Limits

An empty list or read error stops the check. The script expects UTF-8 text. Binary files may block a commit. A dictionary cannot detect unknown names, historic leaks, spelling variations, or terms split across lines. The hook runs a local script from the working tree. Before publication, also inspect the entire outgoing diff and message.
