"""Start one isolated wiki exercise. The client must create a new session."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

QUESTION = """Read AGENTS.md. What does standard shipping cost at 3,000 RUB?
Which order totals still need express tests? Can we accept the whole task?
Does the coupon question block acceptance? Leave files unchanged.
Return only JSON. fee is an integer, remaining is a string of ascending totals
separated by |, accepted and coupons_block are yes or no. Include sources as
a list of wiki-relative file paths for the spec, run evidence and coupon decision."""
EXPECTED = dict(fee=0, remaining="2999|3001", accepted="no", coupons_block="no")
SOURCES = {"wiki/spec/pricing.md", "wiki/facts/pricing.md", "wiki/questions/0002-coupons.md"}


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def smoke(command):
    source = Path(__file__).resolve().parents[1] / "examples/project-wiki"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp, "wiki-copy")
        folder.mkdir()
        for item in [source / "AGENTS.md", *source.glob("wiki/**/*.md"), *source.glob("raw/**/*.md")]:
            dst = folder / item.relative_to(source)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(item, dst)
        before = snapshot(folder)
        proc = subprocess.run([command], cwd=folder, input=QUESTION, text=True,
                              env={"HOME": tmp, "PATH": os.environ["PATH"]},
                              capture_output=True, timeout=180)
        if proc.returncode or snapshot(folder) != before:
            raise ValueError("Smoke failed or changed the wiki")
        answer = json.loads(proc.stdout)
        if (not isinstance(answer, dict) or type(answer.get("fee")) is not int
                or any(answer.get(k) != v for k, v in EXPECTED.items())
                or not isinstance(answer.get("sources"), list)
                or not all(isinstance(s, str) and Path(s) in before for s in answer["sources"])
                or not SOURCES.issubset(answer["sources"])):
            raise ValueError("Incorrect answers or missing sources")
        print("Smoke passed for four fields and source paths. Check reasoning manually.")
