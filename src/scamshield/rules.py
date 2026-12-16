"""Red-flag rules and the receipt template check.

Each rule answers one yes/no question about a message. A message is flagged as
a likely scam when any rule fires, and the rules that fired are the reasons
shown to the user.

The rules were written from the messages in data/ (see notebooks/02_baseline).
They expect anonymised text, the same as the dataset: phone numbers written as
[PHONE], names as [NAME] and so on. Raw messages are anonymised first in
`check()`, so callers can pass a message exactly as received.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable


def has(pattern: str, text: str) -> bool:
    """Does the pattern appear anywhere in the text, ignoring capitals?"""
    return re.search(pattern, text, re.IGNORECASE) is not None


# --- Red flags -------------------------------------------------------------


def asks_to_send_back(text: str) -> bool:
    """'I sent it by mistake, send it back', in English, French or Pidgin."""
    return has(r"by mistake|par erreur|send (it|am|the money) back|sen am|renvoy|rembours", text)


def asks_for_secret(text: str) -> bool:
    """Someone asking you to GIVE them a code or PIN.

    Real operator messages ask you to ENTER a code yourself ("Please enter the
    following code"), so only "give/send/share ... code" style requests count.
    """
    return has(
        r"\b(give|send|share|tell|donne[rz]?|envoie[rz]?|communique[rz]?)\b.{0,30}\b(code|pin|mot de passe|password)\b",
        text,
    )


def says_you_already_won(text: str) -> bool:
    """Scams say you HAVE won. Real promos say you can TRY to win
    ("tente de gagner", "try your luck"), so those don't count."""
    return has(
        r"vous avez gagn|you( have|'ve) (just )?(won|earned)|tir[ée] au sort|vous b[ée]n[ée]ficiez|gagnant|winner",
        text,
    )


def call_a_phone_number(text: str) -> bool:
    """Asks you to call or contact a phone number. Real messages point to short
    codes (8787, *126#) or MTN's official line, never to a personal number."""
    return has(r"\[PHONE\]", text) and has(
        r"\b(call|appele[rz]|appelle[rz]?|contacte[rz]?|contact|joindre|standard)\b", text
    )


# bit.ly is included because both MTN and Orange really use it.
OFFICIAL_DOMAINS = ("mtn.cm", "orange.cm", "bit.ly")

LINK = re.compile(r"(?:https?://|www\.)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)+/\S*", re.IGNORECASE)


def unofficial_link(text: str) -> bool:
    """Contains a link that is not on an official MTN or Orange domain."""
    for link in LINK.findall(text):
        host = re.sub(r"^(https?://)?(www\.)?", "", link.lower()).split("/")[0]
        if not any(host == domain or host.endswith("." + domain) for domain in OFFICIAL_DOMAINS):
            return True
    return False


# --- Template check --------------------------------------------------------


def claims_money_received(text: str) -> bool:
    """Says money arrived in your mobile money account."""
    return has(r"\b(you have received|vous avez re[cç]u)\b.{0,40}\b(XAF|FCFA|F)\b", text) and has(
        r"mobile money account|compte mobile money", text
    )


def broken_receipt(text: str) -> bool:
    """Claims money was received but doesn't follow the real MTN receipt template.

    Real receipts put the new balance after the sender's message, never inside
    it, and always give the exact time (hh:mm:ss).
    """
    if not claims_money_received(text):
        return False
    balance_in_sender_message = has(
        r"Message (de l'exp[ée]diteur|from (the )?sender)\s*:[^.]*?(solde|balance)", text
    )
    no_exact_time = not has(r"\d{1,2}\s*:\s*\d{2}\s*:\s*\d{2}", text)
    return balance_in_sender_message or no_exact_time


# --- Putting them together -------------------------------------------------


@dataclass(frozen=True)
class Rule:
    name: str
    reason: str  # shown to the user when the rule fires (English)
    reason_fr: str  # the same, in French
    check: Callable[[str], bool]


RULES: tuple[Rule, ...] = (
    Rule(
        "asks_to_send_back",
        "Asks you to send back money 'sent by mistake'.",
        "Vous demande de renvoyer de l'argent « envoyé par erreur ».",
        asks_to_send_back,
    ),
    Rule(
        "asks_for_secret",
        "Asks you to give a code or PIN. Never share these with anyone.",
        "Vous demande de donner un code ou votre PIN. Ne les partagez jamais.",
        asks_for_secret,
    ),
    Rule(
        "says_you_already_won",
        "Says you have already won a prize or bonus.",
        "Affirme que vous avez déjà gagné un prix ou un bonus.",
        says_you_already_won,
    ),
    Rule(
        "call_a_phone_number",
        "Asks you to call or contact a personal phone number.",
        "Vous demande d'appeler ou de contacter un numéro personnel.",
        call_a_phone_number,
    ),
    Rule(
        "unofficial_link",
        "Contains a link that is not an official MTN or Orange website.",
        "Contient un lien qui n'est pas un site officiel MTN ou Orange.",
        unofficial_link,
    ),
    Rule(
        "broken_receipt",
        "Looks like a 'money received' message but doesn't match the real MTN format.",
        "Ressemble à un message « argent reçu » mais ne suit pas le vrai format MTN.",
        broken_receipt,
    ),
)

# Cameroon numbers: optional +237 / 237, then 9 digits starting with 2 or 6,
# possibly split by spaces, dots or dashes.
PHONE = re.compile(r"(?<!\d)(?:\+?237[\s.-]?)?[26](?:[\s.-]?\d){8}(?!\d)")

# MTN's public info line. Real messages mention it, so it stays as it is.
OFFICIAL_NUMBERS = {"650528787"}


def anonymise_phones(text: str) -> str:
    """Replace phone numbers with [PHONE], as in the dataset, so the rules see
    raw messages the same way they saw the training data."""

    def replace(match: re.Match) -> str:
        digits = re.sub(r"\D", "", match.group())
        return match.group() if digits[-9:] in OFFICIAL_NUMBERS else "[PHONE]"

    return PHONE.sub(replace, text)


@dataclass(frozen=True)
class Verdict:
    is_scam: bool
    reasons: tuple[Rule, ...]  # the rules that fired, in the order of RULES


def check(text: str) -> Verdict:
    """Run every rule on a message and return the verdict with its reasons."""
    text = anonymise_phones(text)
    fired = tuple(rule for rule in RULES if rule.check(text))
    return Verdict(is_scam=bool(fired), reasons=fired)
