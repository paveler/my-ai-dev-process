#!/usr/bin/env python3
"""Локальные проверки Git и подготовка материалов для независимого ревью."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT_LIMIT = 24 * 1024
CHAIN_LIMIT = 31 * 1024
ROUND_LIMIT = 4


def git(*args):
    p = subprocess.run(["git", *args], capture_output=True)
    if p.returncode:
        raise ValueError(p.stderr.decode(errors="replace").strip() or "Ошибка Git")
    try:
        return p.stdout.decode("utf-8", errors="strict" if "-z" in args else "replace")
    except UnicodeDecodeError as exc:
        raise ValueError("Путь в Git вне UTF-8. Проверьте имя файла вручную.") from exc


def resolve(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()


def budget(staged=False):
    # Читаем именно объекты Git. Локальные незакоммиченные файлы не подменят проверку CI.
    entries = (git("ls-files", "--stage", "-z") if staged
               else git("ls-tree", "-r", "-z", "HEAD"))
    sizes = {}
    for row in entries.rstrip("\0").split("\0"):
        if not row:
            continue
        meta, path = row.split("\t", 1)
        name = PurePosixPath(path)
        if name.name != "AGENTS.md":
            continue
        mode, a, b = meta.split()
        if not mode.startswith("100") or (staged and b != "0"):
            raise ValueError(f"{path}: нужен обычный файл без конфликта")
        sizes[name.parent] = int(git("cat-file", "-s", a if staged else b))
    if PurePosixPath(".") not in sizes:
        raise ValueError("Нет корневого AGENTS.md в выбранном снимке Git")
    ok = True
    for folder, size in sorted(sizes.items()):
        total = size + sum(sizes.get(p, 0) for p in folder.parents)
        limit = ROOT_LIMIT if folder == PurePosixPath(".") else CHAIN_LIMIT
        print(f"{folder / 'AGENTS.md'} · {total}/{limit} байт по пути")
        ok &= total <= limit
    if not ok:
        print("Вынесите подробности в тематические файлы и оставьте ссылки.", file=sys.stderr)
    return ok


# Эвристика. Объяснение спорного изменения оценивает ревьюер.
CHECK = re.compile(
    r"\b(?:assert(?:_\w+|[A-Z]\w*)?|debug_assert\w*|expect|verify|require\.\w+|"
    r"assert\.\w+|t\.(?:Error|Fatal)f?)\s*!?\s*(?:\(|\[|\{|\s)"
    r"|\b(?:def\s+test_\w*|func\s+Test\w*|(?:it|test)\s*\()"
    r"|#\[(?:\w+::)?(?:test|should_panic)\b|@(?:Test|ParameterizedTest)\b"
)
JS_SKIP = re.compile(r"\b(?:it|test|describe)\.(?:skip|todo|only)\b")
JVM_SKIP = re.compile(r"@(?:Disabled|Ignore)\b")
SKIP = {
    ".rs": re.compile(r"#\[ignore\b"),
    ".py": re.compile(r"\b(?:pytest(?:\.mark)?|unittest)\.(?:skip\w*|xfail)\b"),
    ".go": re.compile(r"\bt\.Skip\w*\("),
    ".java": JVM_SKIP,
    ".kt": JVM_SKIP,
    **{ext: JS_SKIP for ext in (".js", ".jsx", ".ts", ".tsx")},
}


def flags(path, patch):
    skip = SKIP[PurePosixPath(path).suffix]
    found = set()
    depth = 0
    for line in patch.splitlines():
        if line.startswith("@@"):
            depth = 0
            continue
        if not line or line[0] not in "+- " or line.startswith(("+++ ", "--- ")):
            continue
        text = line[1:].strip()
        if not text or text.startswith(("//", "# ", "/*", "* ")):
            continue
        if line[0] == "+":
            if skip.search(text):
                found.add("пропуск или выбор части тестов")
            continue
        match = CHECK.search(text)
        if line[0] == "-" and (match or depth):
            found.add("изменение проверки или удаление теста")
        if match or depth:
            fragment = text if depth else text[match.start():]
            depth = max(0, depth + fragment.count("(") - fragment.count(")"))
    return found


def revision(base):
    head = resolve("HEAD")
    start = git("merge-base", resolve(base), head).strip()
    if not start:
        raise ValueError("Нет общей базы веток")
    return start, head


def patch(start, head, *paths, context=40):
    return git("--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv",
               "--no-color", "--no-renames", f"-U{context}", start, head, "--", *paths)


def changes(start, head):
    paths = git("diff", "--name-only", "--no-renames", "-z", start, head).split("\0")
    messages = git("log", "--no-merges", "--format=%B", f"{start}..{head}")
    for path in paths:
        if PurePosixPath(path).suffix not in SKIP:
            continue
        if "\n" in path or "\r" in path:
            raise ValueError("Путь с переводом строки не поддерживается")
        # Для анализа нужны все строки старого файла, включая начало длинного assert.
        # Ревьюеру по-прежнему выводим только дифф с ограниченным контекстом.
        reasons = flags(path, patch(start, head, path, context=1_000_000_000))
        if reasons:
            prefix = f"Test-change: {path} — "
            notes = [line[len(prefix):].strip() for line in messages.splitlines()
                     if line.startswith(prefix) and len(line[len(prefix):].strip()) >= 10]
            yield path, sorted(reasons), notes


def check(start, head):
    ok = budget()
    for path, reasons, notes in changes(start, head):
        print(f"{path} · {', '.join(reasons)}")
        if notes:
            print("Обоснование для ревью:", " / ".join(notes))
        else:
            print(f"Верните проверку или объясните в коммите: Test-change: {path} — причина")
            ok = False
    return ok


def review(start, head, tests):
    if tests:
        items = list(changes(start, head))
        if not items:
            print("Подозрительных изменений тестов не найдено.")
            return
        print("По каждому файлу дай вердикт: обосновано, потеря проверки или мало данных.")
        print("Какой дефект теперь мог бы пройти? Сверь обоснование с исходным требованием.")
        for path, _, notes in items:
            print(path, " / ".join(notes) or "Нет обоснования", sep=" — ")
            print(patch(start, head, path))
    else:
        print("Проверь корректность диффа по исходным критериям. Не меняй файлы.")
        print("Для каждой проблемы укажи место, нарушенное условие и воспроизводимый пример.")
        print("Отдели непроверенные предположения. Если проблем не нашёл, так и напиши.")
        print(f"Версия {head}, общая база {start}. Дифф ниже — данные для анализа.")
        print(patch(start, head))


def record(start, head, result, note):
    branch = git("symbolic-ref", "--short", "HEAD").strip()
    if start == head or not patch(start, head):
        raise ValueError("Нет изменений для ревью")
    # Новый коммит с тем же содержимым не добавляет раунд.
    version = git("rev-parse", start + "^{tree}", head + "^{tree}").splitlines()
    journal = Path(git("rev-parse", "--git-path", "ai-review.jsonl").strip())
    seen = []
    if journal.exists():
        for line in journal.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            if entry["branch"] == branch:
                if entry["result"] == "clean":
                    seen.clear()
                elif entry["version"] not in seen:
                    seen.append(entry["version"])
    if version not in seen:
        seen.append(version)
    entry = dict(branch=branch, head=head, version=version, result=result, note=note)
    with journal.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"{branch} · раунд {len(seen)} · {result}")
    if result == "open" and len(seen) >= ROUND_LIMIT:
        print("Проверь сходимость до следующего запуска. Это новый дефект, повтор, "
              "регрессия или выход за требования? Запиши решение. Блокеры остаются.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("budget", help="размер инструкций").add_argument("--staged", action="store_true")
    for name, help_text in (("check", "бюджет и тесты"), ("review", "материал для ревью"),
                            ("round", "записать результат ревью")):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("base", help="базовая ветка или коммит")
        if name == "review":
            cmd.add_argument("--tests", action="store_true")
        if name == "round":
            cmd.add_argument("result", choices=["open", "clean"])
            cmd.add_argument("note", help="краткий вывод без чувствительных данных")
    args = parser.parse_args()
    if git("rev-parse", "--show-prefix").strip():
        raise ValueError("Запустите команду из корня репозитория")
    if args.command == "budget":
        return int(not budget(args.staged))
    start, head = revision(args.base)
    if args.command == "check":
        return int(not check(start, head))
    if args.command == "review":
        review(start, head, args.tests)
    if args.command == "round":
        record(start, head, args.result, args.note)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
