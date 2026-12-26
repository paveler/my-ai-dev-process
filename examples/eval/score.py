"""Compare paired runs of the same task in fresh sessions."""
import csv
from pathlib import Path
import sys

EXPECTED = {"fee": "0", "remaining": "2999|3001", "accepted": "no", "coupons_block": "no"}


def report(path):
    groups = {"A": {}, "B": {}}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            group = groups[row["variant"]]
            pair = row["pair"]
            if not pair or pair in group:
                raise ValueError("Check the pair IDs")
            tokens, seconds = int(row["tokens"]), int(row["seconds"])
            if min(tokens, seconds) < 0:
                raise ValueError("Usage cannot be negative")
            passed = all(row[key] == value for key, value in EXPECTED.items())
            group[pair] = passed, tokens, seconds
    a, b = groups.values()
    if not a or a.keys() != b.keys():
        raise ValueError("Provide complete A/B pairs")
    for name, group in groups.items():
        ok, tokens, seconds = map(sum, zip(*group.values()))
        print(f"{name} · exact answers {ok}/{len(group)}, {tokens} tokens, {seconds} seconds")
    print("Pairs with different outcomes")
    for pair in sorted(a):
        if a[pair][0] != b[pair][0]:
            print(pair, "B performed better" if b[pair][0] else "A performed better")


if __name__ == "__main__":
    try:
        report(Path(sys.argv[1]))
    except (KeyError, ValueError, IndexError, OSError, TypeError, csv.Error) as error:
        sys.exit(f"Check the measurements file ({error})")
