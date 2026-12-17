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


Span = tuple[int, int]  # start and end position of a red flag in the message


def find(pattern: str, text: str) -> list[Span]:
    """Where the pattern appears in the text, ignoring capitals."""
    return [m.span() for m in re.finditer(pattern, text, re.IGNORECASE)]


# --- Red flags -------------------------------------------------------------


SEND_BACK = r"by mistake|par erreur|send (it|am|the money) back|sen am|renvoy|rembours"


def asks_to_send_back(text: str) -> bool:
    """'I sent it by mistake, send it back', in English, French or Pidgin."""
    return has(SEND_BACK, text)


# "envoie", "envoyez", "envoyer": the French verb is spelled with an i or a y.
SECRET = (
    r"\b(give|send|share|tell|donne[rz]?|envo[iy]e[rz]?|communique[rz]?)\b.{0,30}"
    r"\b(code|pin|mot de passe|password)\b"
)


def asks_for_secret(text: str) -> bool:
    """Someone asking you to GIVE them a code or PIN.

    Real operator messages ask you to ENTER a code yourself ("Please enter the
    following code"), so only "give/send/share ... code" style requests count.
    """
    return has(SECRET, text)


WON = r"vous avez gagn\w*|you( have|'ve) (just )?(won|earned)|tir[ée] au sort|vous b[ée]n[ée]ficiez|gagnant|winner"


def says_you_already_won(text: str) -> bool:
    """Scams say you HAVE won. Real promos say you can TRY to win
    ("tente de gagner", "try your luck"), so those don't count."""
    return has(WON, text)


CALL = r"\b(call|appele[rz]|appelle[rz]?|contacte[rz]?|contact|joindre|standard)\b"


def call_a_phone_number(text: str) -> bool:
    """Asks you to call or contact a phone number. Real messages point to short
    codes (8787, *126#) or MTN's official line, never to a personal number."""
    return has(r"\[PHONE\]", text) and has(CALL, text)


# bit.ly is included because both MTN and Orange really use it.
OFFICIAL_DOMAINS = ("mtn.cm", "orange.cm", "bit.ly")

LINK = re.compile(r"(?:https?://|www\.)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)+/\S*", re.IGNORECASE)


def unofficial_links(text: str) -> list[Span]:
    """Where the links that are not on an official MTN or Orange domain are."""
    spans = []
    for link in LINK.finditer(text):
        host = re.sub(r"^(https?://)?(www\.)?", "", link.group().lower()).split("/")[0]
        if not any(host == domain or host.endswith("." + domain) for domain in OFFICIAL_DOMAINS):
            spans.append(link.span())
    return spans


def unofficial_link(text: str) -> bool:
    """Contains a link that is not on an official MTN or Orange domain."""
    return bool(unofficial_links(text))


# Typing your PIN or a code to "receive" money. Receiving is automatic: a PIN
# always approves money LEAVING your account. Scammers say "enter your code to
# receive / validate the money" while a real withdrawal request waits on the phone.
ENTER = r"\b(enter|type|input|dial|entre[rz]?|saisi(r|ssez)|tape[rz]?|compose[rz]?)\b"
PIN_OR_CODE = r"\b(pin|code|mot de passe|password)\b"
ENTER_PIN = ENTER + r".{0,40}?" + PIN_OR_CODE
TO_RECEIVE = (
    r"\b(to receive|pour recevoir|to accept|pour accepter|to unlock|pour d[ée]bloquer|to release"
    r"|pour lib[ée]rer|to validate (the|my|your) (money|transfer|transaction|deposit)"
    r"|pour valider (le transfert|la transaction|l'argent|le d[ée]p[oô]t)|money (go|fit|can) enter)\b"
)


def pin_to_receive(text: str) -> bool:
    """Asks you to enter your PIN or a code in order to receive money."""
    return has(ENTER_PIN, text) and has(TO_RECEIVE, text)


# --- Template check --------------------------------------------------------


RECEIVED = r"\b(you have received|vous avez re[cç]u)\b.{0,40}\b(XAF|FCFA|F)\b"
BALANCE_IN_SENDER_MESSAGE = r"Message (de l'exp[ée]diteur|from (the )?sender)\s*:[^.]*?(solde|balance)"
EXACT_TIME = r"\d{1,2}\s*:\s*\d{2}\s*:\s*\d{2}"


def claims_money_received(text: str) -> bool:
    """Says money arrived in your mobile money account."""
    return has(RECEIVED, text) and has(r"mobile money account|compte mobile money", text)


def broken_receipt(text: str) -> bool:
    """Claims money was received but doesn't follow the real MTN receipt template.

    Real receipts put the new balance after the sender's message, never inside
    it, and always give the exact time (hh:mm:ss).
    """
    if not claims_money_received(text):
        return False
    return has(BALANCE_IN_SENDER_MESSAGE, text) or not has(EXACT_TIME, text)


def broken_receipt_spans(text: str) -> list[Span]:
    """Points at the balance inside the sender's message when it's there,
    otherwise at the 'you have received' claim that has no exact time."""
    return find(BALANCE_IN_SENDER_MESSAGE, text) or find(RECEIVED, text)


# --- Putting them together -------------------------------------------------


@dataclass(frozen=True)
class Rule:
    name: str
    reason: str  # shown to the user when the rule fires (English)
    reason_fr: str  # the same, in French
    check: Callable[[str], bool]
    # Where the red flag is in the raw message, for highlighting. Runs on the
    # message as received, so phone numbers are found with PHONE, not [PHONE].
    where: Callable[[str], list[Span]]


RULES: tuple[Rule, ...] = (
    Rule(
        "asks_to_send_back",
        "Asks you to send back money 'sent by mistake'.",
        "Vous demande de renvoyer de l'argent « envoyé par erreur ».",
        asks_to_send_back,
        lambda text: find(SEND_BACK, text),
    ),
    Rule(
        "asks_for_secret",
        "Asks you to give a code or PIN. Never share these with anyone.",
        "Vous demande de donner un code ou votre PIN. Ne les partagez jamais.",
        asks_for_secret,
        lambda text: find(SECRET, text),
    ),
    Rule(
        "says_you_already_won",
        "Says you have already won a prize or bonus.",
        "Affirme que vous avez déjà gagné un prix ou un bonus.",
        says_you_already_won,
        lambda text: find(WON, text),
    ),
    Rule(
        "call_a_phone_number",
        "Asks you to call or contact a personal phone number.",
        "Vous demande d'appeler ou de contacter un numéro personnel.",
        call_a_phone_number,
        lambda text: find(CALL, text) + personal_numbers(text),
    ),
    Rule(
        "unofficial_link",
        "Contains a link that is not an official MTN or Orange website.",
        "Contient un lien qui n'est pas un site officiel MTN ou Orange.",
        unofficial_link,
        unofficial_links,
    ),
    Rule(
        "broken_receipt",
        "Looks like a 'money received' message but doesn't match the real MTN format.",
        "Ressemble à un message « argent reçu » mais ne suit pas le vrai format MTN.",
        broken_receipt,
        broken_receipt_spans,
    ),
    Rule(
        "pin_to_receive",
        "Asks you to enter your PIN or a code to receive money. Receiving money never needs your PIN.",
        "Vous demande d'entrer votre PIN ou un code pour recevoir de l'argent. Recevoir de l'argent "
        "ne demande jamais votre PIN.",
        pin_to_receive,
        lambda text: find(ENTER_PIN, text) + find(TO_RECEIVE, text),
    ),
)

# Cameroon numbers: optional +237 / 237, then 9 digits starting with 2 or 6,
# possibly split by spaces, dots or dashes.
PHONE = re.compile(r"(?<!\d)(?:\+?237[\s.-]?)?[26](?:[\s.-]?\d){8}(?!\d)")

# MTN's public info line. Real messages mention it, so it stays as it is.
OFFICIAL_NUMBERS = {"650528787"}


def is_official(number: str) -> bool:
    return re.sub(r"\D", "", number)[-9:] in OFFICIAL_NUMBERS


def personal_numbers(text: str) -> list[Span]:
    """Where the phone numbers that aren't an official line are."""
    return [m.span() for m in PHONE.finditer(text) if not is_official(m.group())]


def anonymise_phones(text: str) -> str:
    """Replace phone numbers with [PHONE], as in the dataset, so the rules see
    raw messages the same way they saw the training data."""

    return PHONE.sub(lambda m: m.group() if is_official(m.group()) else "[PHONE]", text)


# --- Beyond red flags ----------------------------------------------------------
# These don't make a message a scam, but they change what the person should do.

# A real MTN / Orange prompt asking for your PIN to approve a payment or a
# withdrawal. It is genuine, but it TAKES money: fine if you started it, the
# trap if someone just told you they sent you money.
PIN_ONLY = r"\b(pin|code secret|mot de passe|password)\b"  # not "code": login codes are fine
DEBIT = r"\b(withdraw\w*|retrait|payment|paiement|pay|payer|d[ée]bit\w*|purchase|achat)\b"


def asks_pin_to_pay(text: str) -> bool:
    """A prompt to type your PIN to approve money leaving your account."""
    asks_pin = has(ENTER + r".{0,40}?" + PIN_ONLY, text) or has(r"\b(pin|code secret)\s*:", text)
    return asks_pin and has(DEBIT, text)


def takes_money_spans(text: str) -> list[Span]:
    return find(ENTER + r".{0,40}?" + PIN_ONLY, text) + find(DEBIT, text)


# Says money came in (any wording), as opposed to the strict template check above.
MONEY_IN = r"\b(you have received|you received|vous avez re[cç]u|d[ée]p[oô]t effectu[ée])\b"

# The genuine "money received" formats seen in data/. A message that says money
# came in but matches none of them is either fake or a format we haven't seen
# yet: MTN and Orange change their templates, so we say "unknown", not "fake".
# When a new real format appears, add it here (tests/test_dataset.py fails until then).
TIME = r"\d{4}-\d{2}-\d{2} \d{1,2}:\d{2}:\d{2}"
KNOWN_RECEIPTS = (
    ("mtn_received_en", r"You have received [\d.,]+ ?XAF from .{1,80}? on your mobile money account at " + TIME
     + r"\. Message from sender ?:"),
    ("mtn_received_en_old", r"You have received [\d.,]+ ?XAF of .{1,80}? on your Mobile Money " + TIME
     + r" account\. Message from the sender ?:"),
    ("mtn_received_fr", r"Vous avez re[cç]u [\d.,]+ ?XAF de .{1,80}? sur votre compte mobile money (à )?" + TIME
     + r"\. Message de l'exp[ée]diteur ?:"),
    ("mtn_airtime_received", r"Y'ello, you have received [\d.,]+ ?FCFA airtime from "),
    ("orange_deposit", r"D[ée]p[oô]t effectu[ée] par .{1,60}? to .{1,80}?\. Informations d[ée]taill[ée]es ?: "
     r"Montant de transaction ?: [\d.,]+ ?FCFA"),
)


def says_money_came_in(text: str) -> bool:
    return has(MONEY_IN, text)


def matches_known_receipt(text: str) -> bool:
    return any(has(pattern, text) for _, pattern in KNOWN_RECEIPTS)


@dataclass(frozen=True)
class Verdict:
    is_scam: bool
    reasons: tuple[Rule, ...]  # the rules that fired, in the order of RULES


def check(text: str) -> Verdict:
    """Run every rule on a message and return the verdict with its reasons."""
    text = anonymise_phones(text)
    fired = tuple(rule for rule in RULES if rule.check(text))
    return Verdict(is_scam=bool(fired), reasons=fired)


@dataclass(frozen=True)
class Assessment:
    """What a message is, for the person reading it.

    kind is one of:
      "scam"            red flags found (reasons says which)
      "takes_money"     a PIN prompt that approves a payment or withdrawal
      "unknown_format"  says money arrived, in no format we know: verify it
      "clean"           nothing found (which doesn't prove it's safe)
    """

    kind: str
    reasons: tuple[Rule, ...]


def classify(text: str) -> Assessment:
    verdict = check(text)
    if verdict.is_scam:
        return Assessment("scam", verdict.reasons)
    text = anonymise_phones(text)
    if asks_pin_to_pay(text):
        return Assessment("takes_money", ())
    if says_money_came_in(text) and not matches_known_receipt(text):
        return Assessment("unknown_format", ())
    return Assessment("clean", ())


def highlight(text: str) -> list[tuple[str, str | None]]:
    """Split the message into pieces, each tagged with the name of the rule
    that flags it, or None for the parts that aren't a red flag. A PIN prompt
    that takes money has its key words tagged "takes_money".

    Joining the pieces gives back the message exactly. When two red flags
    overlap, the one that starts first is kept.
    """
    assessment = classify(text)
    if assessment.kind == "takes_money":
        found = [(start, end, "takes_money") for start, end in takes_money_spans(text)]
    else:
        found = [(start, end, rule.name) for rule in assessment.reasons for start, end in rule.where(text)]
    spans = sorted(span for span in found if span[1] > span[0])
    pieces: list[tuple[str, str | None]] = []
    position = 0
    for start, end, name in spans:
        if start < position:
            continue  # overlaps a red flag already marked
        if start > position:
            pieces.append((text[position:start], None))
        pieces.append((text[start:end], name))
        position = end
    if position < len(text):
        pieces.append((text[position:], None))
    return pieces
