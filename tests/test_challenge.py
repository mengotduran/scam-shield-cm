"""The "Real or fake?" cards in demo/challenge.py get the answers they're meant to.

The challenge only works as a demo if ScamShield's answers are the ones the
cards were written for: every real message clean, every pop-up recognised as
taking money, and the one fake it can't catch yet (the Pidgin "new number"
scam) still missed, so the page stays honest about it.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "demo"))

from challenge import CARDS  # noqa: E402
from scamshield.rules import classify  # noqa: E402


class ChallengeCards(unittest.TestCase):
    def test_real_messages_are_clean(self):
        for card in CARDS:
            if not card.is_scam:
                self.assertEqual(classify(card.text).kind, "clean", card.text[:60])

    def test_popups_take_money(self):
        for card in CARDS:
            if card.kind == "popup":
                self.assertEqual(classify(card.text).kind, "takes_money", card.text[:60])

    def test_scamshield_misses_exactly_one_fake(self):
        missed = [c for c in CARDS if c.is_scam and classify(c.text).kind == "clean"]
        self.assertEqual(len(missed), 1)
        self.assertIn("new number", missed[0].text)

    def test_popups_have_a_story(self):
        for card in CARDS:
            if card.kind == "popup":
                self.assertTrue(card.story_en and card.story_fr)


if __name__ == "__main__":
    unittest.main()
