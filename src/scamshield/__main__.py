"""Check a message from the command line.

    PYTHONPATH=src python -m scamshield "Vous avez gagné 2 000 000 FCFA..."
    echo "message" | PYTHONPATH=src python -m scamshield
"""

import sys

from .rules import classify

NEVER_PIN = "Never enter your PIN to receive money. If a PIN pop-up appears and you didn't start a payment, reject it."


def main() -> None:
    text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
    if not text.strip():
        sys.exit('Usage: python -m scamshield "message to check"')

    assessment = classify(text)
    if assessment.kind == "scam":
        print("Likely scam. Red flags:")
        for rule in assessment.reasons:
            print(f"  - {rule.reason}")
    elif assessment.kind == "takes_money":
        print("This takes money from your account: entering your PIN approves a payment or withdrawal.")
        print("Only do it if you started this payment yourself. " + NEVER_PIN)
    elif assessment.kind == "unknown_format":
        print("Unknown format: this says money arrived, but matches no MTN or Orange receipt format we know.")
        print("Check your balance yourself (*126# on MTN, #150# on Orange). " + NEVER_PIN)
    else:
        print("No red flags found. That doesn't prove it's safe: if in doubt, check your balance yourself.")
        print(NEVER_PIN)


if __name__ == "__main__":
    main()
