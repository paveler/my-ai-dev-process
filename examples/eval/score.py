"""Сравнение парных прогонов одной задачи в свежих сессиях."""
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
                raise ValueError("Проверьте номера пар")
            tokens, seconds = int(row["tokens"]), int(row["seconds"])
            if min(tokens, seconds) < 0:
                raise ValueError("Отрицательный расход")
            passed = all(row[key] == value for key, value in EXPECTED.items())
            group[pair] = passed, tokens, seconds
    a, b = groups.values()
    if not a or a.keys() != b.keys():
        raise ValueError("Нужны полные пары A и B")
    for name, group in groups.items():
        ok, tokens, seconds = map(sum, zip(*group.values()))
        print(f"{name} · точных ответов {ok}/{len(group)}, токенов {tokens}, секунд {seconds}")
    print("Пары с изменением результата")
    for pair in sorted(a):
        if a[pair][0] != b[pair][0]:
            print(pair, "лучше B" if b[pair][0] else "лучше A")


if __name__ == "__main__":
    try:
        report(Path(sys.argv[1]))
    except (KeyError, ValueError, IndexError, OSError, TypeError, csv.Error) as error:
        sys.exit(f"Проверьте файл измерений ({error})")
