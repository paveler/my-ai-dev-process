"""Validate this wiki using Python 3.10+ and the standard library."""
import argparse
from datetime import date
import hashlib
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\n]+)\)")
TYPES = {"index", "overview", "log", "fact", "spec", "decision", "question", "stage", "ops"}


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


# Keep the original on-disk format readable for existing wikis.
CODE_TAGS = ("Code:", "Код:")
MANIFEST_HEADERS = ("| Date |", "| Дата |", "|---")


# Use a separate Code: repo/path:line@commit line. Paths may contain spaces.
def check_ref(line, repos, fresh=False):
    match = re.fullmatch(r" ([\w.-]+)/(.+):(\d+)@([a-f0-9]{7,40})", line.partition(":")[2])
    if not match or match[1] not in repos:
        return "use Code: name/path:line@hash and supply a matching --repo"
    alias, path, number, commit = match.groups()
    if not 1 <= len(number) <= 9 or not int(number):
        return "line numbers start at 1"
    cmd = ["git", "-C", repos[alias]]
    try:
        # Resolve commit objects directly to avoid matching a branch of the same name.
        rev = subprocess.check_output(cmd + ["rev-parse", "--disambiguate=" + commit],
                                      stderr=subprocess.DEVNULL).decode().splitlines()
        if len(rev) != 1 or subprocess.check_output(
                cmd + ["cat-file", "-t", rev[0]], stderr=subprocess.DEVNULL) != b"commit\n":
            return "missing commit or ambiguous short hash"
        blob = subprocess.check_output(cmd + ["cat-file", "blob", rev[0] + ":" + path],
                                       stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return "could not read the specified file from Git"
    lines = blob.split(b"\n")
    if int(number) > len(lines) or not lines[int(number) - 1].strip():
        return "no nonempty line at this revision"
    if fresh:
        if subprocess.run(cmd + ["merge-base", "--is-ancestor", rev[0], "HEAD"]).returncode:
            print(f"stale · outside HEAD history · {line}")
        else:
            current = subprocess.run(cmd + ["cat-file", "blob", "HEAD:" + path], capture_output=True)
            pos = int(number) - 1
            fragment = b"\n".join(lines[max(0, pos-2):pos+3])
            if current.returncode or b"\n" + fragment + b"\n" not in b"\n" + current.stdout + b"\n":
                print(f"stale · cited fragment changed or disappeared · {line}")
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--fresh", action="store_true", help="warn on stale current facts")
    args = parser.parse_args()
    if args.fresh and not args.repo:
        parser.error("--fresh needs --repo")
    repos = {}
    for item in args.repo:
        alias, _, path = item.partition("=")
        if not alias or not path or alias in repos:
            parser.error("use a distinct name for each --repo name=path")
        repos[alias] = path
    refs = 0
    errors = []
    wiki = ROOT / "wiki"
    index = wiki / "index.md"
    raw = ROOT / "raw"
    manifest = raw / "MANIFEST.md"
    pages = set(wiki.rglob("*.md"))
    required = {index, wiki / "overview.md", wiki / "log.md", manifest}
    indexed = set()
    registered = set()

    def problem(path, message):
        errors.append(f"{path.relative_to(ROOT)} — {message}")

    def target(path, link):
        if re.match(r"^(?:https?://|mailto:|#)", link):
            return None
        dest = (path.parent / link.split("#")[0]).resolve()
        if not dest.is_relative_to(ROOT) or not dest.exists():
            problem(path, f"check the link {link}")
            return None
        return dest

    for path in sorted(pages | required):
        if not path.is_file() or not path.resolve().is_relative_to(ROOT):
            problem(path, "expected a file inside the wiki")
            continue
        text = path.read_text(encoding="utf-8")
        if path == manifest:
            for row in text.splitlines():
                if not row.startswith("|") or row.startswith(MANIFEST_HEADERS):
                    continue
                cells = [c.strip() for c in row.strip("|").split("|")]
                if len(cells) != 4 or not valid_date(cells[0]) or not cells[1]:
                    problem(path, "check the date, origin and four manifest columns")
                    continue
                link = LINK.fullmatch(cells[2])
                src = target(path, link[1]) if link else None
                if not src or not src.is_file() or not src.is_relative_to(raw) or src == manifest:
                    problem(path, "expected a local source inside raw/")
                    continue
                if src in registered:
                    problem(path, f"duplicate source {src.name}")
                registered.add(src)
                if hashlib.sha256(src.read_bytes()).hexdigest() != cells[3]:
                    problem(src, "SHA-256 differs from the manifest")
            continue

        front = re.match(r"---\n(.*?)\n---\n", text, re.S)
        fields = {}
        for line in front[1].splitlines() if front else []:
            key, _, value = line.partition(":")
            fields[key] = value.strip()
        kind = fields.get("type")
        if kind not in TYPES or not fields.get("title") or not fields.get("status"):
            problem(path, "provide title, a known type and status")
        if not valid_date(fields.get("updated", "")):
            problem(path, "check updated")
        if kind == "question" or path.is_relative_to(wiki / "questions"):
            if not fields.get("owner"):
                problem(path, "specify owner")
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith(CODE_TAGS):
                refs += 1
                if repos:
                    error = check_ref(line, repos, args.fresh and kind == "fact"
                                      and fields.get("status") != "historical")
                    if error:
                        problem(path, f"line {n} — {error}")
        for link in LINK.findall(text):
            dest = target(path, link)
            if path == index and dest:
                indexed.add(dest)

    for page in sorted(pages - indexed - {index}):
        problem(page, "missing link from wiki/index.md")
    for src in sorted(raw.rglob("*")):
        if src.is_file() and src != manifest and src not in registered:
            problem(src, "no entry in raw/MANIFEST.md")
    if repos and not refs:
        errors.append("No Code: lines found to check")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Wiki checked. Pages — {len(pages)}, sources — {len(registered)}.")
    if refs:
        print(f"Code references checked — {refs}." if repos else
              f"Skipped {refs} code references. Supply --repo to verify them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
