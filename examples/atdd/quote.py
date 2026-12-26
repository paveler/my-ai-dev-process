"""List available shipping rates for a shopper's order total in whole rubles."""
import argparse


def fee(total, express=False):
    if express:
        return 500
    return 0 if total >= 3000 else 300


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("total", type=int)
    args = parser.parse_args()
    if args.total < 0:
        parser.error("Order total must be nonnegative")
    print(f"Standard {fee(args.total)} RUB")
    print(f"Express {fee(args.total, express=True)} RUB")
