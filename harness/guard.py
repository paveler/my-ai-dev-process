"""Diff heuristics shared by the branch check and focused review."""
from pathlib import PurePosixPath
import re
import subprocess
import sys

def git(*args):
    p = subprocess.run(["git", *args], capture_output=True)
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace").strip() or "Git command failed")
    try:
        return p.stdout.decode("utf-8", errors="strict" if "-z" in args else "replace")
    except UnicodeDecodeError as exc:
        raise ValueError("Git path is not UTF-8. Inspect the filename manually.") from exc


def resolve(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()


# Heuristics flag changes. A reviewer evaluates the explanation.
CHECK = re.compile(
    r"\b(?:assert(?:_\w+|[A-Z]\w*)?|debug_assert\w*|expect|verify|require\.\w+|"
    r"assert\.\w+|t\.(?:Error|Fatal)f?)\s*!?\s*(?:\(|\[|\{|\s)"
    r"|\b(?:def\s+test_\w*|func\s+(?:\([^)]*\)\s*)?(?:Test|Example|Fuzz|Benchmark)\w*\s*\(|(?:it|test)\s*\()"
    r"|#\[(?:\w+::)?(?:test|should_panic)\b|@(?:Test|ParameterizedTest)\b"
)
JS_SKIP = re.compile(r"\b(?:it|test|describe)\.(?:skip|todo|only)\b")
JVM_SKIP = re.compile(r"@(?:Disabled|Ignore)\b")
SKIP = {
    ".rs": re.compile(r"#\[ignore\b"),
    ".py": re.compile(r"\b(?:pytest(?:\.mark)?|unittest)\.(?:skip\w*|xfail)\b|\b(?:skipTest|SkipTest)\s*\("),
    ".go": re.compile(r"\bt\.Skip\w*\("),
    ".java": JVM_SKIP,
    ".kt": JVM_SKIP,
    **{ext: JS_SKIP for ext in (".js", ".jsx", ".ts", ".tsx")},
}


def fixture(path):
    p = PurePosixPath(path)
    return (bool(set(p.parts) & {"fixtures", "__fixtures__", "__snapshots__", "testdata", "__mocks__"})
            or p.name == "conftest.py" or p.suffix in {".golden", ".snap"})


def is_test_path(path):
    p = PurePosixPath(path)
    return (fixture(path) or bool(set(p.parts) & {"test", "tests", "__tests__", "specs"})
            or p.name.startswith("test_") or p.stem.endswith(("_test", ".test", ".spec", "Test")))


def dirty():
    paths = git("diff", "--no-renames", "--name-only", "-z", "HEAD").split("\0")
    paths += git("diff", "--cached", "--no-renames", "--name-only", "-z").split("\0")
    paths += git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    for path in sorted(set(paths) - {""}):
        if is_test_path(path) or path.endswith(".rs"):
            print(f"Warning: uncommitted test or possible inline test excluded: {path}", file=sys.stderr)


# Ignore braces and exit keywords inside single-line literals. This remains
# a heuristic, not a parser for multiline strings or language-specific syntax.
LITERAL = re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`""")
EXIT = re.compile(r"\b(?:return|continue|break)\b")
BINDING = re.compile(
    r"\b([A-Z][A-Z_0-9]*)\b(?:\s*(?:\.\w+|\[[^\]]+\]))*\s*"
    r"(?::[^:=;]*)?(?:[-+*/%&|^]|<<|>>|:)?=(?!=|>)"
)


def terminal_expectation(code, lines, position):
    """Allow a simple returned JS assertion only before a simple callback terminator."""
    if not re.fullmatch(r"\s*return\s+(?:await\s+)?expect\s*\([^;]*\)\s*;?\s*", code):
        return False
    for index in range(position + 1, len(lines)):
        row = lines[index]
        if row.startswith((" ", "+")) and row[1:].strip():
            return bool(re.fullmatch(r"\}\s*\)\s*;?", row[1:].strip()))
    return False


def flags(path, patch):
    suffix = PurePosixPath(path).suffix
    skip = SKIP.get(suffix)
    lines = patch.splitlines()
    is_test = is_test_path(path)
    inline = False
    python_indent = None
    braces = 0
    found = set()
    value_depth = 0
    old_names = {name for row in lines if row.startswith((" ", "-"))
                 for name in re.findall(r"\b[A-Z][A-Z_0-9]*\b", row)}
    depth = 0
    if is_test and "\ndeleted file mode " in patch:
        found.add("removed test file")
    existing = "\nnew file mode " not in patch
    if fixture(path) and existing:
        found.add("changed fixture")
    for position, line in enumerate(lines):
        if line.startswith("@@"):
            depth = 0
            continue
        if not line or line[0] not in "+- " or line.startswith(("+++ ", "--- ")):
            continue
        text = line[1:].strip()
        if not text or text.startswith(("//", "# ", "/*", "* ")):
            continue
        code = LITERAL.sub("''", text).split("//", 1)[0]
        # JUnit data annotations may contain balanced array literals before the method.
        if suffix in (".java", ".kt") and re.match(r"@\w+Source\b", code):
            code = re.sub(r"^@\w+Source\s*\([^)]*\)", "", code)
        if line[0] != "-":
            if path.endswith(".py"):
                indent = len(line[1:]) - len(line[1:].lstrip())
                # A multiline test signature can close at the def indentation.
                if python_indent is not None and indent <= python_indent and not text.startswith(")"):
                    inline, python_indent = False, None
                if re.match(r"(?:async )?def test_\w+\s*\(", text):
                    inline, python_indent = True, indent
            elif not inline and re.search(
                    r"#\[(?:\w+::)?test\b|@(?:Test|ParameterizedTest|RepeatedTest|TestFactory|Before(?:Each|All)?)\b|"
                    r"\b(?:it|test|describe|beforeEach|beforeAll)(?:\.\w+)*\s*\(|"
                    r"\bfunc\s+(?:\([^)]*\)\s*)?(?:Test|Example|Fuzz|Benchmark)\w*\s*\(", code):
                inline = True
                braces = 0
            if inline:
                braces += code.count("{") - code.count("}")
        if inline and line[0] == "+" and EXIT.search(code):
            if skip is not JS_SKIP or not terminal_expectation(code, lines, position):
                found.add("early test exit")
        if existing and (is_test or inline):
            # A new assertion may refer to any number of constants. A changed
            # definition removes its previous value on the old side of the diff.
            declaration = re.search(
                r"\b(?:const|static|final)\b|\b[A-Z][A-Z_0-9]*\s*(?::(?!:)|=(?!=))", code)
            bindings = BINDING.findall(code)
            changed_value = line[0] == "-" and (declaration or bindings or value_depth)
            if line[0] != "+" and (value_depth or declaration):
                # Track delimiters on the old side only. Ignore the type portion
                # and unrelated blocks such as a surrounding function body.
                fragment = code if value_depth else code[declaration.start():]
                if not value_depth and "=" in fragment:
                    fragment = fragment.split("=", 1)[1]
                value_depth = max(0, value_depth + sum(fragment.count(c) for c in "([{")
                                  - sum(fragment.count(c) for c in ")]}"))
            mock = line[0] in "+-" and re.search(
                r"\b(?:return_value|side_effect|mockReturnValue\w*|mockResolvedValue\w*|mockImplementation\w*)\b",
                code)
            shadow = line[0] == "+" and any(name in old_names for name in bindings)
            if changed_value or shadow or mock:
                found.add("changed test constant or mock")
        if not path.endswith(".py") and line[0] != "-" and braces <= 0 and "}" in code:
            inline = False
        if line[0] == "+":
            if skip and skip.search(text):
                found.add("skipped tests or restricted selection")
            continue
        match = CHECK.search(text)
        if line[0] == "-" and (match or depth):
            found.add("changed assertion or removed test")
        if match or depth:
            fragment = text if depth else text[match.start():]
            depth = max(0, depth + fragment.count("(") - fragment.count(")"))
    return found


def revision(base):
    head = resolve("HEAD")
    start = git("merge-base", resolve(base), head).strip()
    if not start:
        raise ValueError("No common ancestor")
    return start, head


def patch(start, head, *paths, context=40):
    return git("--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv",
               "--no-color", "--no-renames", f"-U{context}", start, head, "--", *paths)


def reasons_for(start, head, path):
    # A sibling commit may have a recent timestamp but cannot explain the edit.
    last = git("--literal-pathspecs", "log", "-1", "--format=%H",
               f"{start}..{head}", "--", path).strip()
    if not last:
        return []
    messages = git("show", "-s", "--format=%B", last) + "\n" + git(
        "log", "--ancestry-path", "--format=%B", f"{last}..{head}")
    prefix = f"Test-change: {path} — "
    return [line[len(prefix):].strip() for line in messages.splitlines()
            if line.startswith(prefix) and len(line[len(prefix):].strip()) >= 10]


def changes(start, head):
    paths = git("diff", "--name-only", "--no-renames", "-z", start, head).split("\0")
    for path in filter(None, paths):
        if PurePosixPath(path).suffix not in SKIP and not is_test_path(path):
            continue
        if "\n" in path or "\r" in path:
            raise ValueError("Paths with line breaks are unsupported")
        reasons = flags(path, patch(start, head, path, context=1_000_000_000))
        if reasons:
            yield path, sorted(reasons), reasons_for(start, head, path)


def guard(start, head, diff=False):
    dirty()
    ok = True
    for path, reasons, notes in changes(start, head):
        print(f"{path} · {', '.join(reasons)}")
        if notes:
            print("Reason for review", " / ".join(notes))
        else:
            print(f"Restore the check or explain it in a commit using Test-change: {path} — reason")
            ok = False
        if diff:
            print(patch(start, head, path))
    return ok


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("--diff", action="store_true")
    args = parser.parse_args()
    sys.exit(0 if guard(*revision(args.base), args.diff) or args.diff else 1)
