"""Check paths, added lines and the commit message for private terms."""
from pathlib import Path
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args])


def main(message):
    rules = Path(git("rev-parse", "--git-common-dir").decode().strip()) / "private-terms"
    if not rules.is_file():
        sys.exit("Missing local private-terms list. See harness/public.md")
    terms = [line.strip().casefold() for line in rules.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if not terms:
        sys.exit("The private-terms list is empty")
    paths = git("diff", "--cached", "--name-only", "--no-renames",
                "--diff-filter=ACMRT", "-z").decode().split("\0")
    diff = git("diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-color",
               "--no-renames", "--unified=0", "--text", "--").decode()
    added = [line[1:] for line in diff.split("\n") if line.startswith("+")]
    for kind, lines in (("path", paths), ("diff", added),
                        ("message", message.read_text(encoding="utf-8").splitlines())):
        for line in lines:
            if any(term in line.casefold() for term in terms):
                sys.exit(f"Private term in {kind}. Check the index and message locally.")


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]))
    except (OSError, UnicodeError, subprocess.CalledProcessError, IndexError):
        sys.exit("Check failed. Provide UTF-8 files, Git and a path to the commit message.")
