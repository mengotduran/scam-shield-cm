"""Checks the rules against the labelled dataset in data/.

data/ is not in git, so these tests are skipped when it isn't there. When
new messages are added, a failure here means a rule now wrongly flags a real
message: look at the ids it prints before changing anything.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from scamshield.data import DATA_DIR  # noqa: E402
from scamshield.rules import check, classify  # noqa: E402

HAS_DATA = any(DATA_DIR.glob("real/*.csv"))


@unittest.skipUnless(HAS_DATA, "no labelled data in data/")
class RulesOnDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scamshield.data import load_messages

        cls.messages = load_messages()
        cls.flagged = cls.messages["text"].apply(lambda t: check(t).is_scam)

    def test_no_real_message_is_flagged(self):
        real = self.messages[~self.messages["is_scam"]]
        false_alarms = real.loc[self.flagged[real.index], "id"].tolist()
        self.assertEqual(false_alarms, [], f"Real messages flagged as scams: {false_alarms}")

    def test_every_real_receipt_is_a_known_format(self):
        # MTN and Orange change their templates. When a real "money received"
        # message stops matching KNOWN_RECEIPTS, ScamShield would call it an
        # unknown format: add the new format to rules.KNOWN_RECEIPTS.
        real = self.messages[~self.messages["is_scam"]]
        unknown = real.loc[real["text"].apply(lambda t: classify(t).kind == "unknown_format"), "id"].tolist()
        self.assertEqual(unknown, [], f"Real messages in a format ScamShield doesn't know: {unknown}")

    def test_scams_caught(self):
        # Not a pass/fail target: the rules were written from these scams.
        # Printed so the number is visible on every run.
        scams = self.messages[self.messages["is_scam"]]
        caught = int(self.flagged[scams.index].sum())
        print(f"\n  rules catch {caught}/{len(scams)} scams in data/", end="")
        self.assertGreater(caught, 0)


if __name__ == "__main__":
    unittest.main()
