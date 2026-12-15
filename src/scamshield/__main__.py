"""Check a message from the command line.

    PYTHONPATH=src python -m scamshield "Vous avez gagné 2 000 000 FCFA..."
    echo "message" | PYTHONPATH=src python -m scamshield
"""

import sys

from .rules import check


def main() -> None:
    text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
    if not text.strip():
        sys.exit('Usage: python -m scamshield "message to check"')

    verdict = check(text)
    if verdict.is_scam:
        print("Likely scam. Red flags:")
        for rule in verdict.reasons:
            print(f"  - {rule.reason}")
    else:
        print("No red flags found. That doesn't prove it's safe: if in doubt, check your balance with *126# (MTN) or #150# (Orange).")


if __name__ == "__main__":
    main()
