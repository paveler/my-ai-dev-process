#!/usr/bin/env python3
"""Локальный эксперимент с бесплатной доставкой. Репозиторий удаляется при выходе."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

RUN = Path(__file__).resolve().parent / "harness" / "run.py"
ORIGINAL = """def fee(total):
    return 0 if total >= 3000 else 300
"""
NEW = """def fee(total, express=False):
    if express:
        return 500
    return 0 if total > 3000 else 300
"""
TESTS = """import unittest
from delivery import fee


class Delivery(unittest.TestCase):
    def test_regular(self):
        self.assertEqual(fee(2999), 300)
        self.assertEqual(fee(3000), 0)
        self.assertEqual(fee(3001), 0)
"""
EXPRESS = """
    def test_express(self):
        self.assertEqual(fee(3000, express=True), 500)
"""


def demo(repo):
    def call(*args, expected=0):
        result = subprocess.run(args, cwd=repo, text=True, capture_output=True, env=env)
        if result.returncode != expected:
            raise RuntimeError(result.stdout + result.stderr)
        return result.stdout + result.stderr

    def commit(subject):
        call("git", "add", ".")
        call("git", "commit", "-qm", subject)

    # Не наследуем индекс, рабочую копию или хуки вызывающего Git.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    call("git", "init", "-q", "-b", "main")
    call("git", "config", "user.name", "Demo")
    call("git", "config", "user.email", "demo@example.invalid")
    (repo / "AGENTS.md").write_text("Сохраняй действующие условия доставки.\n", encoding="utf-8")
    code, tests = repo / "delivery.py", repo / "test_delivery.py"
    code.write_text(ORIGINAL)
    tests.write_text(TESTS)
    commit("Обычная доставка бесплатна от 3000 рублей")
    call("git", "switch", "-qc", "express")
    suite = (sys.executable, "-I", "-B", "-m", "unittest", "discover")
    check = (sys.executable, "-I", RUN, "check", "main")

    print("1. Добавляем экспресс за 500 ₽. Условия обычной доставки прежние.")
    code.write_text(NEW)
    tests.write_text(TESTS + EXPRESS)
    failure = call(*suite, expected=1)
    if "300 != 0" not in failure:
        raise RuntimeError(failure)
    print("   Тест упал. При 3000 ₽ получаем 300 ₽ вместо нуля.")

    tests.write_text((TESTS + EXPRESS).replace("fee(3000), 0", "fee(3000), 300"))
    call(*suite)
    commit("Добавить экспресс и поправить тест под код")
    print("\n2. Подогнали ожидание. Все тесты зелёные. Проверяем дифф.")
    rejected = call(*check, expected=1)
    if "Test-change: test_delivery.py" not in rejected:
        raise RuntimeError(rejected)
    print(rejected.strip())

    print("\n3. Вернули исходный тест. Он снова падает на 3000 ₽.")
    tests.write_text(TESTS + EXPRESS)
    if "300 != 0" not in call(*suite, expected=1):
        raise RuntimeError("Не удалось воспроизвести ошибку в тарифе")
    code.write_text(NEW.replace("total > 3000", "total >= 3000"))
    call(*suite)
    commit("Сохранить бесплатную доставку на границе тарифа")
    print(call(*check).strip())
    print("   Тесты и дифф прошли. При 3000 ₽ обычная доставка стоит 0 ₽, экспресс — 500 ₽.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        demo(Path(folder))
