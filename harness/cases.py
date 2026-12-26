"""Collect observations from immutable Git inputs. Run in a disposable CI worker."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PRICING = "examples/project-wiki/wiki/spec/pricing.md"
QUOTE = "examples/atdd/quote.py"


def git(repo, *args):
    proc = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr.decode(errors="replace").strip() or "Missing revision")
    return proc.stdout


def revision(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def approved(repo, ref, path):
    sha = revision(repo, ref)
    original = git(repo, "cat-file", "blob", sha + ":" + path)
    if (original != git(repo, "cat-file", "blob", "HEAD:" + path)
            or original != (Path(repo) / path).read_bytes()):
        raise ValueError(f"{path} differs from approved revision {sha}")
    return sha, original.decode()


def execute(folder, argv, timeout=120):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(argv, cwd=folder, capture_output=True,
                          timeout=timeout, env=env)


def collect(repo, ref, path, report=None):
    """An approved Markdown block lists exact stdout and exit code per command."""
    spec, text = approved(repo, ref, path)
    head = revision(".", "HEAD")
    blocks = re.findall(r"^```acceptance\n(.*?)^```[ \t]*$", text, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("Expected one acceptance block")
    rows = json.loads(blocks[0])
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty case list")
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for row in rows:
            name, argv = row["case"], row["argv"]
            if (not isinstance(name, str) or not name.strip() or name in results
                    or not isinstance(argv, list) or not argv or not all(isinstance(s, str) for s in argv)
                    or not isinstance(row["stdout"], str) or type(row.get("exit", 0)) is not int):
                raise ValueError("Invalid or duplicate case")
            folder = Path(tmp) / str(len(results))
            git(".", "clone", "-q", "--no-checkout", "--no-hardlinks", ".", str(folder))
            git(folder, "checkout", "-q", "--detach", head)
            expected = {"exit": row.get("exit", 0), "stdout": row["stdout"]}
            try:
                result = execute(folder, argv)
                actual = {"exit": result.returncode, "stdout": result.stdout.decode("utf-8")}
            except (OSError, subprocess.TimeoutExpired):
                actual = None
            results[name] = dict(argv=argv, expected=expected, observed=actual)
    return summarize(path, spec, head, "commands", results, report)


def summarize(path, spec, head, target, results, report):
    missing, failed = [], []
    for key, row in results.items():
        if row["observed"] is None:
            missing.append(key)
        elif row["observed"] != row["expected"]:
            failed.append(key)
    record = dict(path=path, spec=spec, head=head, target=target, cases=results,
                  missing=missing, failed=failed)
    print(f"{target} · {len(results)-len(missing)}/{len(results)} observed · {head} · {path}@{spec}")
    for label, names in (("Missing", missing), ("Failed", failed)):
        if names:
            print(label + ": " + ", ".join(names))
    if report:
        Path(report).write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    return bool(results) and not (missing or failed)


# Run the final suite in the repository produced by demo.py. Count calls, not
# source matches. The deliberately broken intermediate commits do not count.
TRACE = """
import contextlib, io, json, pathlib, runpy, sys, unittest
root = pathlib.Path.cwd()
project = root / 'exercise'
project.mkdir()
run = runpy.run_path('demo.py')['demo']
run.__globals__['RUN'] = sys.argv[1]
with contextlib.redirect_stdout(io.StringIO()):
    run(project)
sys.path.insert(0, str(project))
import delivery
fee = delivery.fee
calls = []
def trace(total, express=False):
    price = fee(total, express)
    calls.append([total, 'express' if express else 'standard', price])
    return price
delivery.fee = trace
suite = unittest.defaultTestLoader.discover(str(project))
if not unittest.TextTestRunner().run(suite).wasSuccessful():
    sys.exit(1)
print(json.dumps(calls))
"""


def pricing(ref, target, report):
    spec, text = approved(".", ref, PRICING)
    head = revision(".", "HEAD")
    table = [line.strip("|").split("|") for line in text.splitlines() if line.startswith("|")]
    if ("status: approved" not in text.split("---", 2)[1].splitlines()
            or [v.strip() for v in table[0]] != ["Order total (RUB)", "Standard (RUB)", "Express (RUB)"]):
        raise ValueError("Expected the approved pricing table")
    rows = [(int(t.replace(",", "")), int(a), int(b)) for t, a, b in table[2:]]
    if [row[0] for row in rows] != [2999, 3000, 3001]:
        raise ValueError("Expected the three boundary totals")
    cases = {f"{t}/{service}": dict(expected=price, observed=None)
             for t, a, b in rows for service, price in (("standard", a), ("express", b))}
    with tempfile.TemporaryDirectory() as tmp:
        if target == "demo":
            Path(tmp, "demo.py").write_bytes(git(".", "cat-file", "blob", head + ":demo.py"))
            argv = [sys.executable, "-I", "-B", "-c", TRACE, str(Path(__file__).with_name("run.py"))]
            result = execute(tmp, argv)
            if result.returncode:
                raise ValueError("Demo failed: " + result.stderr[-1000:].decode(errors="replace"))
            for total, service, price in json.loads(result.stdout):
                case = cases[f"{total}/{service}"]
                if case["observed"] is None or case["observed"] == case["expected"]:
                    case["observed"] = price
        else:
            Path(tmp, "quote.py").write_bytes(git(".", "cat-file", "blob", head + ":" + QUOTE))
            for total, _, _ in rows:
                argv = [sys.executable, "-I", "quote.py", str(total)]
                result = execute(tmp, argv)
                if result.returncode:
                    continue
                for service in ("Standard", "Express"):
                    values = [line for line in result.stdout.decode("utf-8").splitlines() if line.startswith(service + " ")]
                    case = cases[f"{total}/{service.lower()}"]
                    case["argv"] = argv
                    if values:
                        price = re.fullmatch(service + r" (\d+) RUB", values[0])
                        case["observed"] = int(price[1]) if price and len(values) == 1 else values
    return summarize(PRICING, spec, head, target, cases, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("wiki")
    parser.add_argument("approved")
    parser.add_argument("path")
    parser.add_argument("--report")
    args = parser.parse_args()
    try:
        sys.exit(0 if collect(args.wiki, args.approved, args.path, args.report) else 1)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
