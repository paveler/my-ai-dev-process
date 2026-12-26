"""Local counts only. Omit names, paths, text and identifiers."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True)


def counts(repo, ref):
    if git(repo, "rev-parse", "--is-shallow-repository").strip() != "false":
        raise ValueError("A full Git history is required")
    rev = git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
    commits = int(git(repo, "rev-list", "--count", "--no-merges", rev))
    subjects = git(repo, "log", "--first-parent", "--merges", "--format=%s", rev)
    merged = len(set(re.findall(r"^Merge pull request #(\d+)\b", subjects, re.M)))
    return rev, commits, merged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki", nargs=2, required=True, metavar=("DIR", "REF"))
    parser.add_argument("--repo", nargs=2, action="append", default=[], metavar=("DIR", "REF"))
    parser.add_argument("--history", type=Path, help="log with headings like ## YYYY-MM-DD … — OK")
    args = parser.parse_args()
    repos = [args.wiki, *args.repo]
    if len({Path(path).resolve() for path, _ in repos}) != len(repos):
        parser.error("duplicate directory")
    versions = [counts(*pair) for pair in repos]
    wiki, rev = args.wiki[0], versions[0][0]
    paths = git(wiki, "ls-tree", "-r", "-z", "--name-only", rev, "--", "wiki/").split("\0")
    pages = [p for p in paths if p.endswith(".md")]
    questions = [p for p in pages if re.fullmatch(r"wiki/questions/\d{4}-[^/]+\.md", p)]
    closed = 0
    for p in questions:
        text = git(wiki, "show", f"{rev}:{p}")
        header = text.split("---\n", 2)
        # Existing wikis may still use the original status label.
        closed += len(header) == 3 and any(
            line in ("status: closed", "status: закрыт") for line in header[1].splitlines())
    result = dict(repos=len(versions), commits=sum(c for _, c, _ in versions),
                  merged=sum(m for _, _, m in versions), pages=len(pages),
                  decisions=sum(bool(re.fullmatch(r"wiki/decisions/\d{4}-[^/]+\.md", p))
                                for p in pages),
                  questions=len(questions), closed=closed)
    if args.history:
        events = re.findall(r"^## (\d{4}-\d\d-\d\d) .* — (OK|AUTH|LIMIT|FAIL)\b",
                            args.history.read_text(encoding="utf-8"), re.M)
        if not events:
            parser.error("no entries match the expected format")
        result["review"] = dict(Counter(state for _, state in events))
        result["range"] = [min(day for day, _ in events), max(day for day, _ in events)]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
