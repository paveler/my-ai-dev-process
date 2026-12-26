"""Проверка соглашений этой вики. Python 3.10+, без сторонних библиотек."""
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


# Отдельная строка «Код: repo/path:line@commit». Путь может содержать пробелы.
def check_ref(line, repos):
    match = re.fullmatch(r"Код: ([\w.-]+)/(.+):(\d+)@([a-f0-9]{7,40})", line)
    if not match or match[1] not in repos:
        return "нужна ссылка Код: имя/путь:строка@хэш и соответствующий --repo"
    alias, path, number, commit = match.groups()
    if not 1 <= len(number) <= 9 or not int(number):
        return "номер строки начинается с 1"
    cmd = ["git", "-C", repos[alias]]
    try:
        # Ищем именно объект commit, а не совпадающее по имени ответвление.
        rev = subprocess.check_output(cmd + ["rev-parse", "--disambiguate=" + commit],
                                      stderr=subprocess.DEVNULL).decode().splitlines()
        if len(rev) != 1 or subprocess.check_output(
                cmd + ["cat-file", "-t", rev[0]], stderr=subprocess.DEVNULL) != b"commit\n":
            return "коммит отсутствует или короткий хэш неоднозначен"
        blob = subprocess.check_output(cmd + ["cat-file", "blob", rev[0] + ":" + path],
                                       stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return "не удалось прочитать указанный файл в Git"
    lines = blob.split(b"\n")
    if int(number) > len(lines) or not lines[int(number) - 1].strip():
        return "нет непустой строки на этой версии"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", default=[], metavar="ИМЯ=ПУТЬ")
    args = parser.parse_args()
    repos = {}
    for item in args.repo:
        alias, _, path = item.partition("=")
        if not alias or not path or alias in repos:
            parser.error("задайте разные имена в формате --repo имя=путь")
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
            problem(path, f"проверьте ссылку {link}")
            return None
        return dest

    for path in sorted(pages | required):
        if not path.is_file() or not path.resolve().is_relative_to(ROOT):
            problem(path, "нужен файл внутри вики")
            continue
        text = path.read_text(encoding="utf-8")
        if path == manifest:
            for row in text.splitlines():
                if not row.startswith("|") or row.startswith(("| Дата |", "|---")):
                    continue
                cells = [c.strip() for c in row.strip("|").split("|")]
                if len(cells) != 4 or not valid_date(cells[0]) or not cells[1]:
                    problem(path, "проверьте дату, происхождение и четыре колонки реестра")
                    continue
                link = LINK.fullmatch(cells[2])
                src = target(path, link[1]) if link else None
                if not src or not src.is_file() or not src.is_relative_to(raw) or src == manifest:
                    problem(path, "нужен локальный источник внутри raw/")
                    continue
                if src in registered:
                    problem(path, f"повтор источника {src.name}")
                registered.add(src)
                if hashlib.sha256(src.read_bytes()).hexdigest() != cells[3]:
                    problem(src, "SHA-256 отличается от реестра")
            continue

        front = re.match(r"---\n(.*?)\n---\n", text, re.S)
        fields = {}
        for line in front[1].splitlines() if front else []:
            key, _, value = line.partition(":")
            fields[key] = value.strip()
        kind = fields.get("type")
        if kind not in TYPES or not fields.get("title") or not fields.get("status"):
            problem(path, "нужны title, известный type и status")
        if not valid_date(fields.get("updated", "")):
            problem(path, "проверьте updated")
        if kind == "question" or path.is_relative_to(wiki / "questions"):
            if not fields.get("owner"):
                problem(path, "укажите owner")
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith("Код:"):
                refs += 1
                if repos:
                    error = check_ref(line, repos)
                    if error:
                        problem(path, f"строка {n} — {error}")
        for link in LINK.findall(text):
            dest = target(path, link)
            if path == index and dest:
                indexed.add(dest)

    for page in sorted(pages - indexed - {index}):
        problem(page, "нет ссылки из wiki/index.md")
    for src in sorted(raw.rglob("*")):
        if src.is_file() and src != manifest and src not in registered:
            problem(src, "нет записи в raw/MANIFEST.md")
    if repos and not refs:
        errors.append("Не найдены строки Код: для проверки")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Вики проверена. Страниц — {len(pages)}, источников — {len(registered)}.")
    if refs:
        print(f"Ссылок на код проверено — {refs}." if repos else
              f"Без --repo пропущены ссылки на код ({refs}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
