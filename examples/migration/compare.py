"""Run both versions on identical inputs and compare responses and persisted state."""
import argparse
from copy import deepcopy


def legacy(total, orders):
    if total < 0:
        return {"status": 400}
    fee = 0 if total >= 3000 else 300
    orders.append({"total": total, "fee": fee})
    return {"status": 201, "fee": fee}


def replacement(total, orders, broken):
    if total < 0:
        return {"status": 400}
    fee = 300 if total < 3000 else 0
    # In the broken version only the stored fee is wrong.
    saved = 300 if broken and total == 3000 else fee
    orders.append({"total": total, "fee": saved})
    return {"status": 201, "fee": fee}


def run(broken):
    failures = 0
    seed = [{"total": 1200, "fee": 300}]
    for total in (-1, 2999, 3000, 3001):
        before, after = deepcopy(seed), deepcopy(seed)
        old = legacy(total, before)
        new = replacement(total, after, broken)
        different = []
        if old != new:
            different.append("response")
        if before != after:
            different.append("state")
        if different:
            failures += 1
            print(total, "mismatch in", ", ".join(different), (old, before), (new, after))
        else:
            print(total, "response and state match")
    return int(failures > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--broken", action="store_true", help="reproduce the boundary error")
    raise SystemExit(run(parser.parse_args().broken))
