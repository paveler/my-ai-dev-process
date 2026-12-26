"""Use the approved pricing table as the acceptance test for the quote CLI."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "examples/project-wiki/wiki/spec/pricing.md"
QUOTE = ROOT / "examples/atdd/quote.py"


def approved_examples():
    """Read just the single three-column table used in this exercise."""
    text = SPEC.read_text(encoding="utf-8")
    if "status: approved" not in text.split("---", 2)[1].splitlines():
        raise ValueError("Pricing spec needs approval")
    rows = [line.strip("|").split("|") for line in text.splitlines() if line.startswith("|")]
    header, _, *body = rows
    if [cell.strip() for cell in header] != ["Order total (RUB)", "Standard (RUB)", "Express (RUB)"]:
        raise ValueError("Unexpected pricing columns")
    examples = [(int(total.replace(",", "")), int(standard), int(express))
                for total, standard, express in body]
    if [row[0] for row in examples] != [2999, 3000, 3001]:
        raise ValueError("Keep all three boundary cases in order")
    return examples


class PricingAcceptance(unittest.TestCase):
    def test_shopper_sees_the_agreed_rates(self):
        for total, standard, express in approved_examples():
            result = subprocess.run([sys.executable, "-I", QUOTE, str(total)],
                                    capture_output=True, text=True, check=True)
            lines = result.stdout.splitlines()
            for service, price in (("Standard", standard), ("Express", express)):
                with self.subTest(total=total, service=service):
                    quotes = [line for line in lines if line.startswith(service + " ")]
                    self.assertEqual(quotes, [f"{service} {price} RUB"])


if __name__ == "__main__":
    unittest.main()
