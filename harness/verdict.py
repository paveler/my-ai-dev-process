"""Store a portable, revision-bound review outside the candidate tree."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def category(message):
    if re.search(r"quota|rate.?limit|429|billing|subscription", message, re.I):
        return "quota"
    if re.search(r"401|auth|login|credential", message, re.I):
        return "auth"
    return "fail"


def fingerprint(base, head, diff):
    return dict(base=base, head=head, sha256=sha256(diff).hexdigest())


def write(path, identity, reviewer, scope, reply, failure=None):
    path = Path(path).resolve()
    if path.is_relative_to(Path.cwd().resolve()):
        raise ValueError("Store review evidence outside the checkout")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    clean = reply == "No findings."
    status = "unavailable" if failure else "clean" if clean else "open"
    record = dict(**identity, reviewer=reviewer, scope=scope, result=status, reason=failure,
                  findings=[] if clean or failure else reply.splitlines(), reproduced=None, note="")
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as out:
        json.dump(record, out, ensure_ascii=False, indent=2)
        out.write("\n")
    Path(out.name).replace(path)
    return status


def verify(path, identity):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or any(data.get(k) != v for k, v in identity.items())
            or data.get("phase") != "final" or not data.get("reviewer") or data.get("scope") != "base"
            or data.get("result") != "clean" or data.get("findings") != [] or data.get("reason")):
        raise ValueError("Missing, stale, partial or unresolved review")
    print(f"Clean review by {data['reviewer']} for {identity['head']}")


def send(adapter, command, material, path, identity, scope, kimi, record, effort, usage):
    if Path(path).resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("Store review evidence outside the checkout")
    reply, failure = "", None
    try:
        if adapter == "kimi":
            reply = kimi(material)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                proc = subprocess.run([command], input=material, text=True, cwd=tmp,
                                      capture_output=True, timeout=900,
                                      env=dict(os.environ, REVIEW_EFFORT=effort))
            for line in proc.stderr.splitlines():
                if line.startswith("REVIEW_USAGE="):
                    try:
                        values = json.loads(line.split("=", 1)[1])
                    except ValueError:
                        continue
                    if isinstance(values, dict):
                        usage.update({k:v for k,v in values.items() if k in
                                      ("calls", "inputOther", "inputCacheRead", "inputCacheCreation", "output")
                                      and type(v) is int and v >= 0})
            if proc.returncode or not proc.stdout.strip():
                failure = {3: "quota", 4: "auth"}.get(proc.returncode, category(proc.stderr))
                raise ValueError(f"Reviewer unavailable ({failure})")
            reply = proc.stdout.strip()
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        failure = failure or category(str(exc))
        write(path, dict(identity, **record("", failure)), command or adapter, scope, "", failure)
        raise
    write(path, dict(identity, **record(reply, None)), command or adapter, scope, reply)
    print(reply)
