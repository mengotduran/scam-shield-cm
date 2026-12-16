"""Tests for each rule, using short made-up snippets (never added to the dataset).

Run from the repository root:

    .venv/bin/python -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from scamshield import rules  # noqa: E402
from scamshield.rules import check  # noqa: E402


class AsksToSendBack(unittest.TestCase):
    def test_flags_refund_requests(self):
        for text in [
            "I sent you 15000 by mistake, please send it back",
            "Je vous ai envoyé 10000 par erreur, renvoyez svp",
            "Abeg I don send money for your number by mistake, sen am back",
        ]:
            self.assertTrue(rules.asks_to_send_back(text), text)

    def test_ignores_normal_transfers(self):
        self.assertFalse(rules.asks_to_send_back("Transfert de 1000 FCFA effectue avec succes"))


class AsksForSecret(unittest.TestCase):
    def test_flags_requests_to_share_a_code(self):
        self.assertTrue(rules.asks_for_secret("Please send me the code you just received"))
        self.assertTrue(rules.asks_for_secret("Donnez-moi votre code PIN pour débloquer"))
        self.assertTrue(rules.asks_for_secret("Envoyez le code reçu par SMS à notre agent"))

    def test_ignores_real_prompts_to_enter_a_code(self):
        # Genuine MTN messages ask you to enter a code yourself.
        self.assertFalse(rules.asks_for_secret("Please enter the following code: 8699 to complete your login."))
        self.assertFalse(rules.asks_for_secret("Enter your PIN code to confirm this transaction"))


class SaysYouAlreadyWon(unittest.TestCase):
    def test_flags_claims_you_have_won(self):
        for text in [
            "Vous avez gagné 2 000 000 FCFA au tirage MoMo",
            "votre numéro a été tiré au sort",
            "You've just earned 1024MB bonus",
            "You have won a prize",
        ]:
            self.assertTrue(rules.says_you_already_won(text), text)

    def test_ignores_chances_to_win(self):
        # Real MTN promos invite you to try your luck.
        self.assertFalse(rules.says_you_already_won("tente de gagner GROS: Laptop, Internet à vie"))
        self.assertFalse(rules.says_you_already_won("237,000 SUPER PRIZES to win. Try your luck on *126#"))


class CallAPhoneNumber(unittest.TestCase):
    def test_flags_calling_a_number(self):
        self.assertTrue(rules.call_a_phone_number("veuillez contacter le standard au [PHONE]"))
        self.assertTrue(rules.call_a_phone_number("Call [PHONE] now to claim"))

    def test_ignores_numbers_without_a_call_to_action(self):
        # A real transfer names the recipient's number; "Appels" is part of a real promo.
        self.assertFalse(rules.call_a_phone_number(
            "Transfert a [NAME] ([PHONE]). Bonus Data & Appels avec TOP DEALS+"))


class UnofficialLink(unittest.TestCase):
    def test_flags_other_domains(self):
        self.assertTrue(rules.unofficial_link("VÉRIFIER https://vreeoffre.com/mtn"))
        self.assertTrue(rules.unofficial_link("http://www.orangecam@.com.myorange.orange.com"))

    def test_allows_official_links(self):
        self.assertFalse(rules.unofficial_link("Télécharge ici: link.mtn.cm/NewMoMoAppRef"))
        self.assertFalse(rules.unofficial_link("Try your luck on bit.ly/MyMoMo1"))
        self.assertFalse(rules.unofficial_link("https://www.orange.cm/fr/arnaques.html"))

    def test_ignores_words_joined_by_a_dot(self):
        self.assertFalse(rules.unofficial_link("Frais: 54 XAF.Prix Cassés chez MoMo"))


class BrokenReceipt(unittest.TestCase):
    REAL = ("You have received 40000 XAF from [NAME] ([PHONE]) on your mobile money account at "
            "2025-12-31 13:38:40. Message from sender: . Your new balance:40151 XAF.")

    def test_accepts_a_real_receipt(self):
        self.assertFalse(rules.broken_receipt(self.REAL))

    def test_flags_balance_inside_sender_message(self):
        fake = ("You have received 70000 XAF from [NAME] on your mobile money account at 2022-12-09 10:01:02 "
                "Message from sender:Your new balance: 145,892 XAF")
        self.assertTrue(rules.broken_receipt(fake))

    def test_flags_missing_time(self):
        fake = self.REAL.replace(" 13:38:40", "")
        self.assertTrue(rules.broken_receipt(fake))

    def test_ignores_messages_that_dont_claim_a_receipt(self):
        self.assertFalse(rules.broken_receipt("Your payment of 200 XAF to MTNC BUNDLES_FORFAITS has been completed"))


class Check(unittest.TestCase):
    def test_returns_every_reason_in_order(self):
        verdict = check("Vous avez gagné 150.000frs! Veuillez contacter le standard au 677 12 34 56")
        self.assertTrue(verdict.is_scam)
        self.assertEqual([r.name for r in verdict.reasons], ["says_you_already_won", "call_a_phone_number"])

    def test_clean_message(self):
        verdict = check(BrokenReceipt.REAL)
        self.assertFalse(verdict.is_scam)
        self.assertEqual(verdict.reasons, ())

    def test_anonymises_raw_phone_numbers_but_keeps_mtn_official_line(self):
        self.assertEqual(rules.anonymise_phones("call +237 677 12 34 56"), "call [PHONE]")
        self.assertEqual(rules.anonymise_phones("call 237677123456"), "call [PHONE]")
        self.assertEqual(rules.anonymise_phones("Info: 8787 or 650528787"), "Info: 8787 or 650528787")
        self.assertEqual(rules.anonymise_phones("WhatsApp 650 528 787"), "WhatsApp 650 528 787")
        # Transaction IDs (11 digits) and amounts are not phone numbers.
        self.assertEqual(rules.anonymise_phones("Transaction Id: 20084929155. 2 000 000 FCFA"),
                         "Transaction Id: 20084929155. 2 000 000 FCFA")


class Highlight(unittest.TestCase):
    def test_marks_the_words_behind_each_red_flag(self):
        text = "Vous avez gagné 150.000frs! Veuillez contacter le standard au 677 12 34 56"
        marked = [(piece, name) for piece, name in rules.highlight(text) if name]
        self.assertEqual(marked, [
            ("Vous avez gagné", "says_you_already_won"),
            ("contacter", "call_a_phone_number"),
            ("standard", "call_a_phone_number"),
            ("677 12 34 56", "call_a_phone_number"),
        ])

    def test_pieces_join_back_into_the_message(self):
        for text in [
            "I sent you 15000 by mistake, please send it back to 677123456",
            "Verify here http://mtn-bonus.xyz/claim now",
            BrokenReceipt.REAL,
            "",
        ]:
            self.assertEqual("".join(piece for piece, _ in rules.highlight(text)), text)

    def test_points_at_the_balance_inside_a_fake_receipt(self):
        text = ("You have received 50000 XAF from JOHN DOE (600000002) on your mobile money account at "
                "2026-12-10 Message from sender: Your new balance: 61,200 XAF.")
        marked = [piece for piece, name in rules.highlight(text) if name == "broken_receipt"]
        self.assertEqual(marked, ["Message from sender: Your new balance"])

    def test_clean_message_has_nothing_marked(self):
        self.assertEqual(rules.highlight(BrokenReceipt.REAL), [(BrokenReceipt.REAL, None)])


if __name__ == "__main__":
    unittest.main()
