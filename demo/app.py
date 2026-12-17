"""ScamShield CM demo.

Two tabs:
- "Real or fake?": a challenge. Read a message, guess if it's real or fake,
  then see what ScamShield said and why. You and ScamShield are both scored.
- "Check a message": paste your own message and get a verdict, with the red
  flags highlighted in the text.

Run locally from the repository root:

    .venv/bin/python demo/app.py

On Hugging Face the scamshield package is copied next to this file (see
demo/deploy.sh); in the repository it is found in ../src.

Privacy: messages are checked in memory and never stored or logged. The
challenge messages are made up (see challenge.py).
"""

import html
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "scamshield").exists():
    sys.path.insert(0, str(HERE.parent / "src"))

import gradio as gr  # noqa: E402

from challenge import CARDS  # noqa: E402
from scamshield import RULES, classify, highlight  # noqa: E402
from scamshield.rules import (  # noqa: E402
    anonymise_phones,
    asks_pin_to_pay,
    matches_known_receipt,
    says_money_came_in,
)

COLLECTOR_URL = "https://scamshield-collector.duranmengot801.workers.dev"
MAX_CHARS = 5000

TEXT = {
    "en": {
        "hero_kicker": "Mobile money scam checker · Cameroon",
        "hero_title": ("Spot the ", "scam", " before you pay."),
        "hero_sub": (
            "Test yourself against real and fake MTN MoMo and Orange Money messages, or paste one you "
            "received. English and French. Nothing you type is stored."
        ),
        "marquee": [
            "Never enter your PIN to receive money",
            "MTN: reply 0 to reject a PIN pop-up",
            "Orange: #150*50# lists pending requests",
            "Check your balance yourself, not the SMS",
            "Never share a code you receive",
        ],
        "nav_cta": "Share a scam",
        "nav_cta_short": "Share",
        "theme": "Switch theme",
        "hud_game": "{n} messages · You vs ScamShield",
        "hud_check": "{n} checks · Nothing stored",
        "hud_safe": "MTN + Orange · Read before your PIN",
        # Challenge tab
        "tab_game": "Real or fake?",
        "game_intro": (
            "Read each message and decide: is it a [[good:real]] MTN or Orange message, or a [[bad:fake]] "
            "sent by a scammer? Then see if ScamShield did better than you."
        ),
        "game_popups": "Some cards are [[warn:PIN pop-ups]] on your phone: decide whether you would enter your PIN.",
        "game_fine": (
            "All messages are made up, with invented names and numbers, but they copy real formats "
            "and real scam tricks."
        ),
        "story_label": "What just happened",
        "progress": "Message {n} of {total}",
        "you_said": "You said: {guess}. ScamShield is checking...",
        "idle_game": "Make your guess. ScamShield scans the message after you.",
        "real": "Real",
        "fake": "Fake",
        "pin": "Enter my PIN",
        "reject": "Reject it",
        "next": "Next message",
        "again": "Play again",
        "popup_title": "Reject it: never enter your PIN to receive money",
        "model_said_takes": "Said: this takes money from you",
        "it_was_real": "It's REAL",
        "it_was_fake": "It's FAKE",
        "you_right": "Right answer",
        "you_wrong": "Wrong answer",
        "model_said_fake": "Said fake",
        "model_said_real": "Said real (no red flags)",
        "you": "You",
        "red_flags": "Red flags ScamShield found",
        "final": "Final score",
        "final_note": (
            "ScamShield v1 uses simple rules written from about 90 real messages. It catches the "
            "scam tricks it knows, and misses the ones it doesn't. Every new scam message people "
            f"share teaches it more: [share one anonymously]({COLLECTOR_URL})."
        ),
        # Check tab
        "tab_check": "Check a message",
        "check_intro": (
            "Paste a suspicious SMS or WhatsApp message. ScamShield tells you if it's [[bad:likely a scam]], "
            "if it [[warn:takes money from you]], if it's in an [[warn:unknown format]], or if it looks "
            "[[good:clear]]."
        ),
        "label": "Message",
        "examples": "Or try an example",
        "placeholder": "Paste the message here",
        "button": "Check",
        "empty": "Paste a message first.",
        "idle_check": "Paste a message and press Check.",
        "scam": "Likely scam",
        "scam_sub": "Red flags found",
        "clean": "No red flags found",
        "clean_sub": "That doesn't prove it's safe: this first version only knows a few types of scam.",
        "takes": "This takes money from your account",
        "takes_sub": (
            "Entering your PIN approves a payment or withdrawal FROM your account. Only do it if you "
            "started this payment yourself. If someone just told you they sent you money, do not enter "
            "your PIN: reject it."
        ),
        "unknown": "Unknown format",
        "unknown_sub": (
            "This message says money arrived, but it doesn't match any MTN or Orange receipt format "
            "ScamShield knows. It may be fake, or the format may have changed. Check your balance "
            "yourself before you do anything."
        ),
        "reject_title": "If a PIN pop-up appears and you didn't start a payment:",
        "status": {"scam": "ALERT", "takes_money": "WARNING", "unknown_format": "UNSURE", "clean": "CLEAR"},
        "highlight_label": "Where the red flags are",
        "highlight_takes": "What takes your money",
        # Footer
        # Stay safe tab. Tiles: (colour, label, title, text, extra); extra "reject" adds REJECT_STEPS.
        "tab_safe": "Stay safe",
        "safe_kicker": "Rule number 1",
        "safe_title": "Never enter your PIN to receive money.",
        "safe_body": (
            "Receiving money is automatic. A PIN always sends money **out** of your account. If anyone "
            "asks you to enter your PIN \"to receive\" or \"to validate\" money, it's a scam."
        ),
        "safe_tiles": [
            ("warn", "Danger", "A PIN pop-up you didn't start?",
             "Someone is trying to take your money. Read it before anything: **what, how much, to whom?** "
             "Then reject it.", "reject"),
            ("good", "Check", "Is something waiting to take your money?",
             "**MTN:** dial *126#. A waiting withdrawal shows up first, as a pop-up: reply `0` to reject it. "
             "If you see the normal menu (check balance, send money...), nothing is waiting.\n\n"
             "**Orange:** dial #150*50#. It lists waiting requests (choose **Refuser**) or says there is no "
             "pending transaction.", None),
            ("info", "Check", "Did the money really arrive?",
             "Don't trust the SMS: anyone can type one. Check your balance yourself: *126# on MTN, #150# "
             "on Orange. If a PIN pop-up appears first, reject it.", None),
            ("bad", "Never", "Never share your PIN or a code",
             "Not with a caller, an \"agent\", a friend or family. MTN and Orange never ask for it.", None),
            ("bad", "Never", "MTN and Orange never use personal numbers",
             "Real messages come from official senders. A call or SMS from a personal number that claims "
             "to be MTN or Orange is a scam.", None),
            ("good", "Help", "Got a scam message?",
             f"[Share it anonymously]({COLLECTOR_URL}) to help teach ScamShield. No name or number needed.",
             None),
        ],
        "about": (
            "Version 1 uses hand-written rules built from about 90 real messages. It can miss scams. "
            "Not affiliated with MTN or Orange. Messages you check are not stored.\n\n"
            f"Received a scam message? [Share it anonymously]({COLLECTOR_URL}) to help improve ScamShield."
        ),
    },
    "fr": {
        "hero_kicker": "Détecteur d'arnaques mobile money · Cameroun",
        "hero_title": ("Repérez l'", "arnaque", " avant de payer."),
        "hero_sub": (
            "Testez-vous sur de vrais et de faux messages MTN MoMo et Orange Money, ou collez un message "
            "reçu. En français et en anglais. Rien de ce que vous tapez n'est conservé."
        ),
        "marquee": [
            "Ne tapez jamais votre PIN pour recevoir de l'argent",
            "MTN : répondez 0 pour refuser une demande de PIN",
            "Orange : #150*50# affiche les demandes en attente",
            "Vérifiez votre solde vous-même, pas le SMS",
            "Ne partagez jamais un code reçu",
        ],
        "nav_cta": "Signaler une arnaque",
        "nav_cta_short": "Signaler",
        "theme": "Changer de thème",
        "hud_game": "{n} messages · Vous contre ScamShield",
        "hud_check": "{n} vérifications · Rien n'est conservé",
        "hud_safe": "MTN + Orange · Lisez avant votre PIN",
        "tab_game": "Vrai ou faux ?",
        "game_intro": (
            "Lisez chaque message et décidez : est-ce un [[good:vrai]] message MTN ou Orange, ou un "
            "[[bad:faux]] envoyé par un escroc ? Puis voyez si ScamShield a fait mieux que vous."
        ),
        "game_popups": (
            "Certaines cartes sont des [[warn:demandes de PIN]] sur votre téléphone : décidez si vous "
            "taperiez votre PIN."
        ),
        "game_fine": (
            "Tous les messages sont inventés, avec de faux noms et numéros, mais ils copient de vrais "
            "formats et de vraies techniques d'arnaque."
        ),
        "story_label": "Ce qui vient de se passer",
        "progress": "Message {n} sur {total}",
        "you_said": "Votre réponse : {guess}. ScamShield vérifie...",
        "idle_game": "Faites votre choix. ScamShield analyse le message après vous.",
        "real": "Vrai",
        "fake": "Faux",
        "pin": "Entrer mon PIN",
        "reject": "Refuser",
        "next": "Message suivant",
        "again": "Rejouer",
        "popup_title": "Refusez : ne tapez jamais votre PIN pour recevoir de l'argent",
        "model_said_takes": "A dit : ceci retire de l'argent",
        "it_was_real": "C'est un VRAI message",
        "it_was_fake": "C'est un FAUX message",
        "you_right": "Bonne réponse",
        "you_wrong": "Mauvaise réponse",
        "model_said_fake": "A dit faux",
        "model_said_real": "A dit vrai (aucun signe d'alerte)",
        "you": "Vous",
        "red_flags": "Signes d'alerte trouvés par ScamShield",
        "final": "Score final",
        "final_note": (
            "ScamShield v1 utilise des règles simples écrites à partir d'environ 90 vrais messages. Il "
            "repère les arnaques qu'il connaît et manque les autres. Chaque nouveau message d'arnaque "
            f"partagé l'aide à apprendre : [partagez-en un anonymement]({COLLECTOR_URL})."
        ),
        "tab_check": "Vérifier",
        "check_intro": (
            "Collez un SMS ou un message WhatsApp suspect. ScamShield vous dit s'il s'agit [[bad:probablement "
            "d'une arnaque]], s'il [[warn:retire de l'argent]], s'il est dans un [[warn:format inconnu]], "
            "ou s'il semble [[good:sans danger]]."
        ),
        "label": "Message",
        "examples": "Ou essayez un exemple",
        "placeholder": "Collez le message ici",
        "button": "Vérifier",
        "empty": "Collez d'abord un message.",
        "idle_check": "Collez un message et appuyez sur Vérifier.",
        "scam": "Arnaque probable",
        "scam_sub": "Signes d'alerte trouvés",
        "clean": "Aucun signe d'alerte trouvé",
        "clean_sub": (
            "Cela ne prouve pas que le message est sûr : cette première version ne connaît que "
            "quelques types d'arnaque."
        ),
        "takes": "Ceci retire de l'argent de votre compte",
        "takes_sub": (
            "Entrer votre PIN approuve un paiement ou un retrait DEPUIS votre compte. Ne le faites que si "
            "vous avez lancé ce paiement vous-même. Si quelqu'un vient de vous dire qu'il vous a envoyé de "
            "l'argent, ne tapez pas votre PIN : refusez."
        ),
        "unknown": "Format inconnu",
        "unknown_sub": (
            "Ce message dit que de l'argent est arrivé, mais il ne correspond à aucun format de reçu MTN "
            "ou Orange connu de ScamShield. Il peut être faux, ou le format a peut-être changé. Vérifiez "
            "votre solde vous-même avant de faire quoi que ce soit."
        ),
        "reject_title": "Si une demande de PIN apparaît alors que vous n'avez lancé aucun paiement :",
        "status": {"scam": "ALERTE", "takes_money": "ATTENTION", "unknown_format": "INCERTAIN", "clean": "OK"},
        "highlight_label": "Où sont les signes d'alerte",
        "highlight_takes": "Ce qui retire votre argent",
        "tab_safe": "Conseils",
        "safe_kicker": "Règle numéro 1",
        "safe_title": "Ne tapez jamais votre PIN pour recevoir de l'argent.",
        "safe_body": (
            "Recevoir de l'argent est automatique. Un PIN fait toujours **sortir** de l'argent de votre "
            "compte. Si quelqu'un vous demande de taper votre PIN « pour recevoir » ou « pour valider » "
            "de l'argent, c'est une arnaque."
        ),
        "safe_tiles": [
            ("warn", "Danger", "Une demande de PIN que vous n'avez pas lancée ?",
             "Quelqu'un essaie de prendre votre argent. Lisez-la avant tout : **quoi, combien, pour qui ?** "
             "Puis refusez-la.", "reject"),
            ("good", "Vérifier", "Quelque chose attend-il de prendre votre argent ?",
             "**MTN :** composez *126#. Un retrait en attente apparaît d'abord, dans une fenêtre : répondez "
             "`0` pour le refuser. Si vous voyez le menu habituel (solde, transfert...), rien n'attend.\n\n"
             "**Orange :** composez #150*50#. Il affiche les demandes en attente (choisissez **Refuser**) ou "
             "indique qu'aucune transaction n'est en attente.", None),
            ("info", "Vérifier", "L'argent est-il vraiment arrivé ?",
             "Ne vous fiez pas au SMS : n'importe qui peut en écrire un. Vérifiez votre solde vous-même : "
             "*126# chez MTN, #150# chez Orange. Si une demande de PIN apparaît d'abord, refusez-la.", None),
            ("bad", "Jamais", "Ne partagez jamais votre PIN ni un code",
             "Ni avec un appelant, ni avec un « agent », ni avec un ami ou un proche. MTN et Orange ne le "
             "demandent jamais.", None),
            ("bad", "Jamais", "MTN et Orange n'utilisent jamais de numéro personnel",
             "Les vrais messages viennent d'expéditeurs officiels. Un appel ou un SMS d'un numéro personnel "
             "qui se dit MTN ou Orange est une arnaque.", None),
            ("good", "Aide", "Vous avez reçu un message d'arnaque ?",
             f"[Partagez-le anonymement]({COLLECTOR_URL}) pour aider ScamShield à apprendre. Ni nom ni "
             "numéro nécessaire.", None),
        ],
        "about": (
            "La version 1 utilise des règles écrites à la main à partir d'environ 90 vrais messages. "
            "Elle peut manquer des arnaques. Sans lien avec MTN ou Orange. Les messages vérifiés ne "
            "sont pas conservés.\n\n"
            f"Vous avez reçu un message d'arnaque ? [Partagez-le anonymement]({COLLECTOR_URL}) "
            "pour aider à améliorer ScamShield."
        ),
    },
}

LANGUAGES = {"EN": "en", "FR": "fr"}

# How to reject a PIN pop-up you didn't start, per operator: (English, French).
# Checked by the project owner on 2026-12-17: MTN rejects with 0; the Orange
# steps (#150*50#, Refuser) are valid. Re-check if MTN or Orange change their menus.
REJECT_STEPS = [
    ("**MTN:** reply `0` on the pop-up to reject it, never your PIN.",
     "**MTN :** répondez `0` sur la fenêtre pour la refuser, jamais votre PIN."),
    ("**Orange:** tap Cancel, then dial #150*50# and choose **Refuser**, so the request is removed for good.",
     "**Orange :** appuyez sur Annuler, puis composez #150*50# et choisissez **Refuser**, pour supprimer "
     "la demande définitivement."),
    ("**Max it app:** open Notifications and tap **Refuser**.",
     "**Application Max it :** ouvrez Notifications et appuyez sur **Refuser**."),
]

# Short tags shown on the highlighted words, per rule: (English, French).
RULE_TAGS = {
    "asks_to_send_back": ("send it back", "renvoyer"),
    "asks_for_secret": ("asks for a code", "demande un code"),
    "says_you_already_won": ("'you won'", "« vous avez gagné »"),
    "call_a_phone_number": ("call a number", "appeler un numéro"),
    "unofficial_link": ("fake link", "faux lien"),
    "broken_receipt": ("fake receipt", "faux reçu"),
    "pin_to_receive": ("PIN to receive", "PIN pour recevoir"),
    "takes_money": ("takes money", "retire de l'argent"),
}

# Made-up examples for the check tab (fake names and numbers), one of each kind,
# offered in a dropdown. EXAMPLE_NAMES gives each one a short name: (English, French).
EXAMPLE_NAMES = [
    ("Fake prize", "Faux gain"),
    ("Fake 'money received' SMS", "Faux SMS « argent reçu »"),
    ("'Sent by mistake' (Pidgin)", "« Envoyé par erreur » (pidgin)"),
    ("PIN pop-up (withdrawal)", "Demande de PIN (retrait)"),
    ("Receipt in an unknown format", "Reçu au format inconnu"),
    ("Real MTN transfer", "Vrai transfert MTN"),
]
EXAMPLES = [
    ["Vous avez gagné 2 000 000 FCFA au tirage MoMo ! Contactez le service promotion au 600 00 00 01 "
     "pour retirer votre prime."],
    ["MobileMoney\nYou have received 50000 XAF from JOHN DOE (600000002) on your mobile money account "
     "at 2026-12-10 Message from sender: Your new balance: 61,200 XAF. Financial Transaction Id: 12345678901."],
    ["Abeg I don send 15000 for your number by mistake, sen am back quick"],
    ["Beware ! 20000 F to be withdrawn from your account! Enter your PIN code to confirm this transaction "
     "No 12345678902 initiated by ETS NGOLO"],
    ["Mobile Money, vous avez reçu 45 000 FCFA de PAUL MBIA le 2026-12-14. Nouveau solde : 52 300 FCFA"],
    ["Transfert de 1000 FCFA effectue avec succes a JEAN DUPONT (237600000003) le 2026-12-14 14:59:55. "
     "FRAIS 6 FCFA. transaction Id: 12345678901. Nouveau solde est: 4428 FCFA."],
]


def rich(text: str) -> str:
    """A tiny markup for page text, turned into safe HTML:
    **bold**, `key`, [label](https://link), and [[good:...]], [[bad:...]] or
    [[warn:...]] for coloured words. USSD codes like *126# or #150*50# become
    key chips on their own (in Markdown their asterisks turned into italics)."""
    out = html.escape(text, quote=False)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\[\[(good|bad|warn):(.+?)\]\]", r'<span class="ss-hl-\1">\2</span>', out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', out)
    out = re.sub(r"`([^`]+)`", r'<code class="ss-key">\1</code>', out)
    out = re.sub(r"(?<![>\w])([*#]\d+(?:\*\d+)*#)", r'<code class="ss-key">\1</code>', out)
    return out


def paragraphs(text: str) -> str:
    return "".join(f"<p>{rich(part)}</p>" for part in text.split("\n\n"))


def intro_html(lang: str, tab: str) -> str:
    """The lead text above a tab's card."""
    t = TEXT[lang]
    if tab == "check":
        return f'<div class="ss-intro"><p>{rich(t["check_intro"])}</p></div>'
    return (
        f'<div class="ss-intro"><p>{rich(t["game_intro"])}</p>'
        f'<div class="ss-callout ss-c-warn">{rich(t["game_popups"])}</div>'
        f'<p class="ss-fine">{rich(t["game_fine"])}</p></div>'
    )


def safe_html(lang: str) -> str:
    """The Stay safe page: rule number 1, then one tile per tip."""
    t = TEXT[lang]
    tiles = []
    for colour, label, title, text, extra in t["safe_tiles"]:
        body = paragraphs(text)
        if extra == "reject":
            body += reject_list(lang)
        tiles.append(
            f'<div class="ss-tile ss-c-{colour}"><div class="ss-kicker">{html.escape(label)}</div>'
            f"<h3>{html.escape(title)}</h3>{body}</div>"
        )
    return (
        '<div class="ss-safe"><div class="ss-hero">'
        f'<div class="ss-kicker">{html.escape(t["safe_kicker"])}</div>'
        f'<h2>{html.escape(t["safe_title"])}</h2>{paragraphs(t["safe_body"])}</div>'
        f'<div class="ss-grid">{"".join(tiles)}</div></div>'
    )


def progress_html(t: dict, n: int, total: int, story: str = "", said: str = "") -> str:
    """Card counter with a progress bar, the pop-up story, and the visitor's answer."""
    percent = round(100 * (n - 1) / total)
    out = (
        f'<div class="ss-progress"><span>{html.escape(t["progress"].format(n=n, total=total))}</span>'
        f'<div class="ss-progress-bar"><div style="width:{percent}%"></div></div></div>'
    )
    if story:
        out += (f'<div class="ss-callout ss-c-warn"><div class="ss-kicker">{html.escape(t["story_label"])}</div>'
                f"{rich(story)}</div>")
    if said:
        out += f'<p class="ss-said">{rich(said)}</p>'
    return out


def example_choices(lang: str) -> list[tuple[str, int]]:
    index = 0 if lang == "en" else 1
    return [(names[index], i) for i, names in enumerate(EXAMPLE_NAMES)]


def use_example(choice):
    """Put the chosen example in the message box (the dropdown holds its number)."""
    return EXAMPLES[choice][0] if choice is not None else gr.update()


def lang_code(language: str) -> str:
    return LANGUAGES.get(language, "en")


def marked_html(text: str, lang: str, title: str = "") -> str:
    """The message as HTML, each red flag marked in red with a short tag."""
    index = 0 if lang == "en" else 1
    parts = []
    for piece, name in highlight(text):
        if name:
            tag = html.escape(RULE_TAGS[name][index])
            parts.append(f'<mark>{html.escape(piece)}</mark><span class="ss-tag">{tag}</span>')
        else:
            parts.append(html.escape(piece))
    heading = f'<div class="ss-marked-title">{html.escape(title)}</div>' if title else ""
    return f'<div class="ss-marked">{heading}<div class="ss-marked-text">{"".join(parts)}</div></div>'


def reasons_list(assessment, lang: str) -> str:
    items = "".join(f"<li>{html.escape(rule.reason_fr if lang == 'fr' else rule.reason)}</li>"
                    for rule in assessment.reasons)
    return f'<ul class="ss-reasons">{items}</ul>'


def reject_list(lang: str) -> str:
    index = 0 if lang == "en" else 1
    items = "".join(f"<li>{rich(step[index])}</li>" for step in REJECT_STEPS)
    return f'<ul class="ss-reasons">{items}</ul>'


def reject_html(lang: str) -> str:
    """How to reject a PIN pop-up, per operator."""
    return note_html(TEXT[lang]["reject_title"]) + reject_list(lang)


VERDICT_STYLE = {"scam": "ss-bad", "takes_money": "ss-warn", "unknown_format": "ss-warn", "clean": "ss-good"}


def verdict_html(kind: str, title: str, body: str, lang: str) -> str:
    """A verdict panel: red for a scam, amber for "careful", green for clean. `body` is HTML."""
    status = TEXT[lang]["status"][kind]
    return (
        f'<div class="ss-verdict {VERDICT_STYLE[kind]}"><div class="ss-verdict-head">'
        f'<span class="ss-status">{html.escape(status)}</span>{html.escape(title)}</div>{body}</div>'
    )


def note_html(text: str) -> str:
    return f'<p class="ss-note">{rich(text)}</p>'


def score_html(t: dict, you: int, model: int, done: int, big: bool = False) -> str:
    """You vs ScamShield, as two counters."""
    if not done:
        return ""
    size = " ss-score-big" if big else ""
    return (
        f'<div class="ss-score{size}">'
        f'<div><span>{html.escape(t["you"])}</span><b>{you}/{done}</b></div>'
        f'<div><span>ScamShield</span><b>{model}/{done}</b></div>'
        "</div>"
    )


# --- Check a message ---------------------------------------------------------
# The check itself takes a millisecond. The scan animation shows each check's
# real result one at a time, so what the visitor sees is what ScamShield
# actually does, just slowed down enough to follow.

STEP_SECONDS = 0.38

# What each rule looks for, shown as a scan step: (English, French).
SCAN_STEPS = {
    "asks_to_send_back": ("Looking for 'send it back' requests", "Recherche de demandes de renvoi"),
    "asks_for_secret": ("Looking for requests for a code or PIN", "Recherche de demandes de code ou PIN"),
    "says_you_already_won": ("Looking for fake prizes", "Recherche de faux gains"),
    "call_a_phone_number": ("Checking phone numbers", "Vérification des numéros"),
    "unofficial_link": ("Checking links", "Vérification des liens"),
    "broken_receipt": ("Comparing with the real MTN receipt format", "Comparaison avec le vrai reçu MTN"),
    "pin_to_receive": ("Looking for 'enter your PIN to receive'", "Recherche de « PIN pour recevoir »"),
    "takes_money": ("Checking for PIN requests that take money", "Recherche de demandes de PIN qui débitent"),
    "known_format": ("Matching known MTN / Orange receipt formats", "Comparaison avec les formats de reçus connus"),
}
SCAN_TEXT = {
    "en": {"ready": "READY", "scanning": "SCANNING", "done": "SCAN COMPLETE",
           "ok": "OK", "found": "FOUND", "warn": "WARNING", "skip": "N/A",
           "flags": "{n} RED FLAG(S)", "none": "NO RED FLAGS",
           "takes_money": "PIN REQUEST: TAKES MONEY", "unknown_format": "UNKNOWN FORMAT"},
    "fr": {"ready": "PRÊT", "scanning": "ANALYSE EN COURS", "done": "ANALYSE TERMINÉE",
           "ok": "OK", "found": "TROUVÉ", "warn": "ATTENTION", "skip": "S.O.",
           "flags": "{n} SIGNE(S) D'ALERTE", "none": "AUCUN SIGNE D'ALERTE",
           "takes_money": "DEMANDE DE PIN : DÉBIT", "unknown_format": "FORMAT INCONNU"},
}
STATUS_CLASS = {"ok": "ss-ok", "found": "ss-bad", "warn": "ss-amber", "skip": "ss-skip"}


def scan_report(message: str) -> list[tuple[str, str]]:
    """Every scan step with its real result: "ok", "found" (red flag),
    "warn" (be careful) or "skip" (doesn't apply to this message)."""
    text = anonymise_phones(message)  # the rules see what check() gives them
    steps = [(rule.name, "found" if rule.check(text) else "ok") for rule in RULES]
    steps.append(("takes_money", "warn" if asks_pin_to_pay(text) else "ok"))
    if says_money_came_in(text):
        steps.append(("known_format", "ok" if matches_known_receipt(text) else "warn"))
    else:
        steps.append(("known_format", "skip"))
    return steps
PREVIEW_CHARS = 400


def scanner_html(message: str, lang: str, report: list[tuple[str, str]], done: int, kind: str = "") -> str:
    """The scan panel: the message with a moving scan line, a progress bar and
    one log line per step. The first `done` steps of `report` are shown with
    their result. Once all are done (`kind` is then the final answer), the
    message is left out: the page shows it below with the red flags marked."""
    words = SCAN_TEXT[lang]
    index = 0 if lang == "en" else 1
    finished = done == len(report)
    percent = round(100 * done / len(report))
    if finished:
        found = sum(status == "found" for _, status in report)
        if found:
            outcome = words["flags"].format(n=found)
        else:
            outcome = words.get(kind, words["none"])
        title = f"{words['done']}: {outcome}"
    else:
        title = f"{words['scanning']}..."

    lines = []
    for name, status in report[:done]:
        lines.append(f'<div>&gt; {SCAN_STEPS[name][index]} ... '
                     f'<b class="{STATUS_CLASS[status]}">{words[status]}</b></div>')
    if not finished:
        current = report[done][0]
        lines.append(f'<div>&gt; {SCAN_STEPS[current][index]} ...<span class="ss-cursor">_</span></div>')

    preview = message if len(message) <= PREVIEW_CHARS else message[:PREVIEW_CHARS] + "..."
    state = "ss-done" if finished else "ss-running"
    return (
        f'<div class="ss-scan {state}">'
        f'<div class="ss-head"><span>SCAMSHIELD // {title}</span><span>{percent}%</span></div>'
        f'<div class="ss-bar"><div style="width:{percent}%"></div></div>'
        + ("" if finished else f'<div class="ss-msg"><div class="ss-laser"></div>{html.escape(preview)}</div>')
        + f'<div class="ss-log">{"".join(lines)}</div>'
        + "</div>"
    )


def idle_panel(lang: str, hint: str) -> str:
    """The scan panel before anything is scanned."""
    return (
        '<div class="ss-scan ss-idle">'
        f'<div class="ss-head"><span>SCAMSHIELD // {SCAN_TEXT[lang]["ready"]}</span><span>0%</span></div>'
        '<div class="ss-bar"><div style="width:0%"></div></div>'
        f'<div class="ss-log"><div>&gt; {html.escape(hint)}<span class="ss-cursor">_</span></div></div>'
        "</div>"
    )


def scan_frames(message: str, lang: str):
    """The scan panel frame by frame, as (html, finished): one step at a time,
    then the finished panel."""
    report = scan_report(message)
    for done in range(len(report)):
        yield scanner_html(message, lang, report, done), False
        time.sleep(STEP_SECONDS)
    yield finished_scan(message, lang), True


def finished_scan(message: str, lang: str) -> str:
    """The finished panel straight away, without the animation."""
    report = scan_report(message)
    return scanner_html(message, lang, report, len(report), classify(message).kind)




def run_check(message: str, language: str):
    lang = lang_code(language)
    t = TEXT[lang]
    if not message or not message.strip():
        return note_html(t["empty"]), gr.update(value=None, visible=False)
    message = message[:MAX_CHARS]
    assessment = classify(message)
    hide = gr.update(value=None, visible=False)
    if assessment.kind == "clean":
        return verdict_html("clean", t["clean"], note_html(t["clean_sub"]), lang), hide
    if assessment.kind == "unknown_format":
        return verdict_html("unknown_format", t["unknown"], note_html(t["unknown_sub"]) + reject_html(lang), lang), hide
    if assessment.kind == "takes_money":
        result = verdict_html("takes_money", t["takes"], note_html(t["takes_sub"]) + reject_html(lang), lang)
        return result, gr.update(value=marked_html(message, lang, t["highlight_takes"]), visible=True)
    body = note_html(t["scam_sub"]) + reasons_list(assessment, lang)
    if any(rule.name in ("broken_receipt", "pin_to_receive") for rule in assessment.reasons):
        body += reject_html(lang)  # a fake receipt or "PIN to receive" usually comes before a PIN pop-up
    result = verdict_html("scam", t["scam"], body, lang)
    return result, gr.update(value=marked_html(message, lang, t["highlight_label"]), visible=True)


def scan(message: str, language: str):
    """Show the scan step by step, then the verdict (the outputs are the
    result, the highlighted message and the scan panel)."""
    lang = lang_code(language)
    if not message or not message.strip():
        yield (*run_check(message, language), idle_panel(lang, TEXT[lang]["idle_check"]))
        return
    message = message[:MAX_CHARS]
    hide = gr.update(value=None, visible=False)
    for frame, finished in scan_frames(message, lang):
        if finished:
            yield (*run_check(message, language), gr.update(value=frame, visible=True))
        else:
            yield "", hide, gr.update(value=frame, visible=True)


# --- Real or fake? -----------------------------------------------------------
# The game state is a small dict kept per visitor by gr.State:
#   order  the card numbers in this game's shuffled order
#   pos    how far through the order we are
#   guess  None while the visitor is deciding, then True (fake / reject) or
#          False (real / enter PIN)
#   you, model  points so far
#
# ScamShield "says fake" when its answer is anything but clean: for a pop-up,
# "this takes money from you" is the warning that should stop you.


def new_game() -> dict:
    order = list(range(len(CARDS)))
    random.shuffle(order)
    return {"order": order, "pos": 0, "guess": None, "you": 0, "model": 0}


def model_flags(card) -> bool:
    return classify(card.text).kind != "clean"


def card_story(card, lang: str) -> str:
    return card.story_fr if lang == "fr" else card.story_en


def guess_labels(card, t: dict) -> tuple[str, str]:
    """The two answer buttons: (says real, says fake)."""
    return (t["pin"], t["reject"]) if card.kind == "popup" else (t["real"], t["fake"])


def render_game(state: dict, language: str):
    """Everything the challenge tab shows, plus the same update for the second
    Next button, which sits under the result on phones."""
    view = render_game_view(state, language)
    return (*view, view[6])


def render_game_view(state: dict, language: str):
    """Everything the challenge tab shows, worked out from the state."""
    lang = lang_code(language)
    t = TEXT[lang]
    total = len(state["order"])

    if state["pos"] >= total:  # game over
        return (
            f'<h2 class="ss-final">{html.escape(t["final"])}</h2>{note_html(t["final_note"])}',
            gr.update(visible=False),  # message
            gr.update(visible=False),  # real button
            gr.update(visible=False),  # fake button
            gr.update(value="", visible=False),  # reveal
            gr.update(value=None, visible=False),  # highlighted message
            gr.update(value=t["again"], visible=True),  # next / again button
            score_html(t, state["you"], state["model"], total, big=True),
            gr.update(value="", visible=False),  # scan panel
        )

    card = CARDS[state["order"][state["pos"]]]
    progress = progress_html(t, state["pos"] + 1, total, card_story(card, lang))
    answered = state["guess"] is not None
    done = state["pos"] + (1 if answered else 0)
    score = score_html(t, state["you"], state["model"], done)

    real_label, fake_label = guess_labels(card, t)
    if not answered:
        return (
            progress,
            gr.update(value=card.text, visible=True),
            gr.update(value=real_label, visible=True),
            gr.update(value=fake_label, visible=True),
            gr.update(value="", visible=False),
            gr.update(value=None, visible=False),
            gr.update(visible=False),
            score,
            gr.update(value=idle_panel(lang, t["idle_game"]), visible=True),
        )

    assessment = classify(card.text)
    flagged = assessment.kind != "clean"

    def row(who: str, text: str, right: bool) -> str:
        mark, kind = ("✓", "ss-yes") if right else ("✗", "ss-no")
        return (f'<div class="ss-row"><span>{html.escape(who)}</span>'
                f'<b class="{kind}">{mark} {html.escape(text)}</b></div>')

    you_right = state["guess"] == card.is_scam
    body = '<div class="ss-rows">' + row(t["you"], t["you_right"] if you_right else t["you_wrong"], you_right)
    if assessment.kind == "takes_money":
        model_said = t["model_said_takes"]
    else:
        model_said = t["model_said_fake"] if flagged else t["model_said_real"]
    body += row("ScamShield", model_said, flagged == card.is_scam) + "</div>"
    if assessment.reasons:
        body += note_html(t["red_flags"]) + reasons_list(assessment, lang)
    body += f'<p class="ss-explain">{rich(card.explain_fr if lang == "fr" else card.explain_en)}</p>'
    if card.kind == "popup":
        body += reject_html(lang)
        title = t["popup_title"]
    else:
        title = t["it_was_fake"] if card.is_scam else t["it_was_real"]
    reveal_html = verdict_html("scam" if card.is_scam else "clean", title, body, lang)
    return (
        progress,
        gr.update(visible=False),  # swap the plain message for the highlighted one
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(value=reveal_html, visible=True),
        gr.update(value=marked_html(card.text, lang), visible=True),
        gr.update(value=t["next"], visible=True),
        score,
        gr.update(value=finished_scan(card.text, lang), visible=True),
    )


def make_guess(says_fake: bool, state: dict, language: str):
    """Record the guess, show ScamShield scanning the message, then reveal."""
    if state["guess"] is not None or state["pos"] >= len(state["order"]):
        yield (state, *render_game(state, language))  # already answered (double tap)
        return
    lang = lang_code(language)
    t = TEXT[lang]
    card = CARDS[state["order"][state["pos"]]]
    real_label, fake_label = guess_labels(card, t)
    said = t["you_said"].format(guess=f"**{fake_label if says_fake else real_label}**")
    progress = progress_html(t, state["pos"] + 1, len(state["order"]), card_story(card, lang), said)
    # The score so far, without this card, so the scan doesn't give the answer away.
    score = score_html(t, state["you"], state["model"], state["pos"])

    state = {**state, "guess": says_fake}
    state["you"] += says_fake == card.is_scam
    state["model"] += model_flags(card) == card.is_scam

    hidden = gr.update(visible=False)
    for frame, finished in scan_frames(card.text, lang):
        if finished:
            break  # the reveal below shows the finished panel
        yield (
            state,
            progress,
            gr.update(visible=True),  # message
            hidden,  # real button
            hidden,  # fake button
            gr.update(value="", visible=False),  # reveal
            gr.update(value=None, visible=False),  # highlighted message
            hidden,  # next button
            score,
            gr.update(value=frame, visible=True),
            hidden,  # next button under the result
        )
    yield (state, *render_game(state, language))


def guess_real(state: dict, language: str):
    yield from make_guess(False, state, language)


def guess_fake(state: dict, language: str):
    yield from make_guess(True, state, language)


def next_card(state: dict, language: str):
    if state["pos"] >= len(state["order"]):
        state = new_game()
    else:
        state = {**state, "pos": state["pos"] + 1, "guess": None}
    return (state, *render_game(state, language))


def start(language: str):
    state = new_game()
    return (state, *render_game(state, language))


# --- Language switch -----------------------------------------------------------


# --- Page chrome: nav, hero, section headers, snow -----------------------------


def nav_brand_html() -> str:
    return '<div class="ss-brand"><span class="ss-dot"></span><span class="hud-label">ScamShield CM</span></div>'


def nav_actions_html(lang: str) -> str:
    """Theme toggle and the "share a scam" link, as nav cells."""
    t = TEXT[lang]
    return (
        '<div class="ss-nav-actions">'
        f'<button type="button" class="ss-nav-cell ss-theme-btn" data-ss-theme aria-label="{html.escape(t["theme"])}" '
        f'title="{html.escape(t["theme"])}"><span class="ss-theme-icon"></span></button>'
        f'<a class="ss-nav-cell ss-cta hud-label" href="{COLLECTOR_URL}" target="_blank" rel="noopener">'
        f'<span class="ss-cta-long">{html.escape(t["nav_cta"])}</span>'
        f'<span class="ss-cta-short">{html.escape(t["nav_cta_short"])}</span></a></div>'
    )


def hero_html(lang: str) -> str:
    t = TEXT[lang]
    before, word, after = t["hero_title"]
    items = "".join(f'<span class="hud-label">{html.escape(item)}</span><span class="ss-marquee-sep">/</span>'
                    for item in t["marquee"])
    track = f'<div class="ss-marquee-track">{items}</div>'
    copy = f'<div class="ss-marquee-track" aria-hidden="true">{items}</div>'
    return (
        '<section class="ss-top">'
        f'<p class="hud-label ss-reveal">{html.escape(t["hero_kicker"])}</p>'
        f'<h1 class="ss-display ss-reveal">{html.escape(before)}<em>{html.escape(word)}</em>{html.escape(after)}</h1>'
        f'<p class="ss-top-sub ss-reveal">{html.escape(t["hero_sub"])}</p>'
        "</section>"
        # The track is drawn twice for a seamless loop; the copy is hidden from screen readers.
        f'<div class="ss-marquee">{track}{copy}</div>'
    )


HUD_NUMBERS = {"game": "01", "check": "02", "safe": "03"}


def hud_html(lang: str, tab: str) -> str:
    """The sticky header bar at the top of each tab: "01 / NAME" and a short tagline."""
    t = TEXT[lang]
    count = {"game": len(CARDS), "check": len(SCAN_STEPS), "safe": 0}[tab]
    tagline = t[f"hud_{tab}"].format(n=count)
    return (
        '<div class="ss-hud">'
        '<span class="ss-rule"></span><span class="ss-tick ss-tick-l"></span><span class="ss-tick ss-tick-r"></span>'
        '<div class="ss-hud-bar">'
        f'<p class="hud-label"><span class="ss-faint">{HUD_NUMBERS[tab]}</span><span class="ss-faint ss-slash">/</span>'
        f'{html.escape(t["tab_" + tab])}</p>'
        f'<p class="hud-label ss-faint ss-hud-tag">{html.escape(tagline)}</p>'
        "</div>"
        # The big name: on screens without the rail, tab switches land here (demo/rail.js).
        f'<p class="ss-hud-title">{html.escape(t["tab_" + tab])}</p>'
        "</div>"
    )


def snow_html() -> str:
    """Slow falling dots in the empty side gutters (wide screens). The values are
    stepped, not random, so every visitor sees the same calm pattern."""
    sides = []
    for side in ("left", "right"):
        flakes = []
        for i in range(10):
            a, b, c, d = ((i * k + off) % 1 for k, off in ((0.618, 0.11), (0.382, 0.37), (0.271, 0.53), (0.737, 0.21)))
            duration = 15 + 12 * c
            flakes.append(
                f'<i class="ss-flake" style="--size:{2.4 + 2.64 * a:.2f}px;--drift:{-4 + 8 * b:.1f}px;'
                f'--duration:{duration:.1f}s;--delay:{-duration * a:.1f}s;opacity:{0.32 + 0.3 * d:.2f};'
                f'left:{20 + 56 * b:.0f}%"></i>'
            )
        sides.append(f'<div class="ss-snow-side ss-snow-{side}">{"".join(flakes)}</div>')
    return f'<div class="ss-snow" aria-hidden="true">{"".join(sides)}</div>'


def switch_language(language: str, state: dict):
    lang = lang_code(language)
    t = TEXT[lang]
    return (
        nav_actions_html(lang),
        hero_html(lang),
        gr.update(label=t["tab_game"]),
        hud_html(lang, "game"),
        intro_html(lang, "game"),
        *render_game(state, language),
        gr.update(label=t["tab_check"]),
        hud_html(lang, "check"),
        intro_html(lang, "check"),
        gr.update(label=t["label"], placeholder=t["placeholder"]),
        gr.update(choices=example_choices(lang), value=None, label=t["examples"]),
        gr.update(value=t["button"]),
        "",  # clear the previous check result, which is in the other language
        gr.update(value=None, visible=False),
        idle_panel(lang, t["idle_check"]),
        gr.update(label=t["tab_safe"]),
        hud_html(lang, "safe"),
        safe_html(lang),
        t["about"],
    )


# --- Page --------------------------------------------------------------------
# Warm off-white / near-black, hairline lines, square corners. Archivo for the
# big headings, Inter for text, Geist Mono for labels, buttons and the scan.
# Content sits in one bordered 1280px column; each tab is a section with a
# sticky "01 / NAME" header under the sticky nav.

THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.neutral,
    secondary_hue=gr.themes.colors.neutral,
    neutral_hue=gr.themes.colors.neutral,
    radius_size=gr.themes.sizes.radius_none,
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("Geist Mono"), "ui-monospace", "monospace"],
).set(
    body_background_fill="#f2f1ee",
    body_text_color="#101014",
    body_text_color_subdued="#1010149e",
    background_fill_primary="#faf9f7",
    background_fill_secondary="#e9e8e4",
    block_background_fill="#faf9f7",
    block_border_color="#10101429",
    block_shadow="none",
    block_label_text_color="#1010149e",
    input_background_fill="#faf9f7",
    input_border_color="#10101466",
    input_border_color_focus="#101014",
    input_shadow="none",
    input_shadow_focus="none",
    button_primary_background_fill="#101014",
    button_primary_background_fill_hover="#101014",
    button_primary_text_color="#f2f1ee",
    button_primary_border_color="#101014",
    button_secondary_background_fill="transparent",
    button_secondary_background_fill_hover="#101014",
    button_secondary_text_color="#101014",
    button_secondary_text_color_hover="#f2f1ee",
    button_secondary_border_color="#10101466",
    color_accent="#101014",
    color_accent_soft="#e9e8e4",
    body_background_fill_dark="#121316",
    body_text_color_dark="#f2f1ee",
    body_text_color_subdued_dark="#f2f1ee99",
    background_fill_primary_dark="#101014",
    background_fill_secondary_dark="#060607",
    block_background_fill_dark="#101014",
    block_border_color_dark="#f2f1ee26",
    block_label_text_color_dark="#f2f1ee99",
    input_background_fill_dark="#060607",
    input_border_color_dark="#f2f1ee66",
    input_border_color_focus_dark="#f2f1ee",
    button_primary_background_fill_dark="#ffffff",
    button_primary_background_fill_hover_dark="#ffffff",
    button_primary_text_color_dark="#0b0b0c",
    button_primary_border_color_dark="#ffffff",
    button_secondary_background_fill_dark="transparent",
    button_secondary_background_fill_hover_dark="#ffffff",
    button_secondary_text_color_dark="#f2f1ee",
    button_secondary_text_color_hover_dark="#0b0b0c",
    button_secondary_border_color_dark="#f2f1ee66",
    color_accent_soft_dark="#060607",
)

# Scroll to the results once a scan ends: on phones the results sit below the
# input, so jump to the scan panel; on wide screens just bring the verdict into view.
SCROLL_JS = """(phoneTarget, wideTarget) => {
  const narrow = window.innerWidth < 900;
  const el = document.getElementById(narrow ? phoneTarget : wideTarget);
  if (el) el.scrollIntoView({behavior: 'smooth', block: narrow ? 'start' : 'nearest'});
}"""


def scroll_to(phone_target: str, wide_target: str) -> str:
    return f"() => ({SCROLL_JS})('{phone_target}', '{wide_target}')"


en = TEXT["en"]
with gr.Blocks(title="ScamShield CM", analytics_enabled=False, fill_width=True) as demo:
    state = gr.State(new_game)
    gr.HTML(snow_html(), elem_id="ss-snow-host")

    with gr.Row(elem_id="ss-nav", equal_height=True):
        gr.HTML(nav_brand_html(), elem_id="ss-brand-cell")
        language = gr.Radio(list(LANGUAGES), value="EN", show_label=False, container=False, elem_id="ss-lang")
        nav_actions = gr.HTML(nav_actions_html("en"), elem_id="ss-actions-cell")

    hero = gr.HTML(hero_html("en"), elem_id="ss-hero-host")

    with gr.Tab(en["tab_game"]) as game_tab:
        game_hud = gr.HTML(hud_html("en", "game"), elem_classes="ss-hud-host")
        game_intro = gr.HTML(intro_html("en", "game"), elem_classes="ss-reveal")
        with gr.Row(elem_classes=["ss-card", "ss-reveal"], equal_height=True):
            with gr.Column(elem_classes="ss-pane", min_width=420):
                progress = gr.HTML()
                card_text = gr.Textbox(show_label=False, lines=6, interactive=False)
                card_marked = gr.HTML(visible=False)
                with gr.Row():
                    real_button = gr.Button(en["real"], size="lg", elem_classes="ss-real")
                    fake_button = gr.Button(en["fake"], size="lg", elem_classes="ss-fake")
                next_button = gr.Button(
                    en["next"], variant="primary", size="lg", visible=False, elem_classes="ss-wide-only"
                )
                score = gr.HTML()
            with gr.Column(elem_classes="ss-pane", min_width=420):
                game_scanner = gr.HTML(idle_panel("en", en["idle_game"]), elem_id="game-scanner")
                reveal = gr.HTML(visible=False, elem_id="game-reveal")
                next_bottom = gr.Button(
                    en["next"], variant="primary", size="lg", visible=False, elem_classes="ss-phone-only"
                )

    with gr.Tab(en["tab_check"]) as check_tab:
        check_hud = gr.HTML(hud_html("en", "check"), elem_classes="ss-hud-host")
        check_intro = gr.HTML(intro_html("en", "check"), elem_classes="ss-reveal")
        with gr.Row(elem_classes=["ss-card", "ss-reveal"], equal_height=True):
            with gr.Column(elem_classes="ss-pane", min_width=420):
                message = gr.Textbox(
                    label=en["label"], placeholder=en["placeholder"], lines=8, max_length=MAX_CHARS
                )
                button = gr.Button(en["button"], variant="primary", size="lg")
                example = gr.Dropdown(
                    choices=example_choices("en"), value=None, label=en["examples"], elem_id="ss-examples",
                    filterable=False,  # a plain list: no keyboard popping up on phones
                )
            with gr.Column(elem_classes="ss-pane", min_width=420):
                scanner = gr.HTML(idle_panel("en", en["idle_check"]), elem_id="check-scanner")
                result = gr.HTML(elem_id="check-result")
                marked = gr.HTML(visible=False)

    with gr.Tab(en["tab_safe"]) as safe_tab:
        safe_hud = gr.HTML(hud_html("en", "safe"), elem_classes="ss-hud-host")
        safe_page = gr.HTML(safe_html("en"))

    with gr.Row(elem_id="ss-footer"):
        about = gr.Markdown(en["about"])

    game_view = [progress, card_text, real_button, fake_button, reveal, card_marked, next_button, score,
                 game_scanner, next_bottom]
    demo.load(start, inputs=language, outputs=[state, *game_view])
    # The scan panel is the progress display, so Gradio's own loading overlay is hidden.
    for guess_button, guess in [(real_button, guess_real), (fake_button, guess_fake)]:
        guess_button.click(
            guess, inputs=[state, language], outputs=[state, *game_view], show_progress="hidden"
        ).then(None, js=scroll_to("game-scanner", "game-reveal"))
    for next_ in (next_button, next_bottom):
        next_.click(next_card, inputs=[state, language], outputs=[state, *game_view])

    example.change(use_example, inputs=example, outputs=message)
    button.click(
        scan, inputs=[message, language], outputs=[result, marked, scanner], show_progress="hidden"
    ).then(None, js=scroll_to("check-scanner", "check-result"))
    language.change(
        switch_language,
        inputs=[language, state],
        outputs=[nav_actions, hero, game_tab, game_hud, game_intro, *game_view, check_tab, check_hud,
                 check_intro, message, example, button, result, marked, scanner, safe_tab, safe_hud, safe_page, about],
    )


CSS = """
/* ---------- Tokens. Colour itself stays for what needs action (verdicts, scan
   results, red flags, rule number 1, the danger card); the rest is ink on paper.
   Gradio adds .dark to <body> in dark mode. Registered with @property so the
   theme toggle can cross-fade them. */
@property --ss-bg { syntax: "<color>"; inherits: true; initial-value: #f2f1ee; }
@property --ss-raised { syntax: "<color>"; inherits: true; initial-value: #faf9f7; }
@property --ss-sunken { syntax: "<color>"; inherits: true; initial-value: #e9e8e4; }
@property --ss-fg { syntax: "<color>"; inherits: true; initial-value: #101014; }
@property --ss-muted { syntax: "<color>"; inherits: true; initial-value: #1010149e; }
@property --ss-faint { syntax: "<color>"; inherits: true; initial-value: #1010146b; }
@property --ss-line { syntax: "<color>"; inherits: true; initial-value: #10101429; }
@property --ss-line-strong { syntax: "<color>"; inherits: true; initial-value: #10101466; }
@property --ss-invert-bg { syntax: "<color>"; inherits: true; initial-value: #101014; }
@property --ss-invert-fg { syntax: "<color>"; inherits: true; initial-value: #f2f1ee; }

:root { --ss-bg: #f2f1ee; --ss-raised: #faf9f7; --ss-sunken: #e9e8e4; --ss-fg: #101014; --ss-muted: #1010149e;
  --ss-faint: #1010146b; --ss-line: #10101429; --ss-line-strong: #10101466; --ss-hover: #e9e8e4;
  --ss-invert-bg: #101014; --ss-invert-fg: #f2f1ee;
  --ss-accent: #059669; --ss-accent-soft: rgba(5, 150, 105, 0.08);
  --ss-danger: #b3261e; --ss-danger-soft: rgba(179, 38, 30, 0.07);
  --ss-warn: #b45309; --ss-warn-soft: rgba(217, 119, 6, 0.08);
  --ss-ease: cubic-bezier(0.215, 0.61, 0.355, 1); --ss-nav-h: 48px; --ss-pad: 40px; }
.dark { --ss-bg: #121316; --ss-raised: #101014; --ss-sunken: #060607; --ss-fg: #f2f1ee; --ss-muted: #f2f1ee99;
  --ss-faint: #f2f1ee61; --ss-line: #f2f1ee26; --ss-line-strong: #f2f1ee66; --ss-hover: #1a1b1f;
  --ss-invert-bg: #ffffff; --ss-invert-fg: #0b0b0c;
  --ss-accent: #34d399; --ss-accent-soft: rgba(52, 211, 153, 0.08);
  --ss-danger: #ff6259; --ss-danger-soft: rgba(255, 98, 89, 0.08);
  --ss-warn: #fbbf24; --ss-warn-soft: rgba(251, 191, 36, 0.08); }
body.ss-theme-anim { transition: --ss-bg .4s, --ss-raised .4s, --ss-sunken .4s, --ss-fg .4s, --ss-muted .4s,
  --ss-faint .4s, --ss-line .4s, --ss-line-strong .4s, --ss-invert-bg .4s, --ss-invert-fg .4s; }
body.ss-theme-anim * { transition-duration: 0s !important; }

/* ---------- Page: one bordered column, nothing outside it but the snow. */
html, body, gradio-app, .gradio-container { background: var(--ss-bg) !important; }
/* Gradio clips overflow on its container, which stops sticky elements from sticking;
   clip only sideways (overflow-x: clip doesn't create a scroll container). */
.gradio-container { padding: 0 !important; overflow: visible !important; overflow-x: clip !important; }
.gradio-container .main.app { max-width: 1280px !important; margin: 0 auto !important; padding: 0 !important;
  border-left: 1px solid var(--ss-line); border-right: 1px solid var(--ss-line); min-height: 100vh;
  position: relative; z-index: 1; }
.gradio-container .main.app > .wrap > .contain > .column { gap: 0 !important; }
footer { display: none !important; }
a { color: var(--ss-fg) !important; text-underline-offset: 3px; text-decoration-color: var(--ss-faint); }
a:hover { text-decoration-color: currentcolor; }
.html-container { padding: 0 !important; }
button { font-weight: 500 !important; }
.hud-label { font-family: var(--font-mono); letter-spacing: .15em; text-transform: uppercase; font-size: .6875rem;
  font-weight: 500; margin: 0; }
.ss-faint { color: var(--ss-faint) !important; }

/* ---------- Nav: 48px, sticky, frosted, items as bordered cells. */
#ss-nav { position: sticky; top: 0; z-index: 50; height: var(--ss-nav-h); gap: 0 !important;
  flex-wrap: nowrap !important; align-items: stretch; border-bottom: 1px solid var(--ss-line);
  background: color-mix(in srgb, var(--ss-bg) 95%, transparent); backdrop-filter: blur(4px); }
#ss-nav > * { flex: 0 0 auto !important; min-width: 0 !important; width: auto !important; border: none !important;
  background: transparent !important; padding: 0 !important; }
#ss-nav > #ss-brand-cell { flex: 1 1 auto !important; }
.ss-brand { height: var(--ss-nav-h); display: flex; align-items: center; gap: 10px; padding: 0 var(--ss-pad); }
.ss-brand .hud-label { color: var(--ss-fg); font-weight: 600; }
.ss-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ss-accent); flex-shrink: 0;
  animation: ss-pulse 2s infinite; }
@keyframes ss-pulse { 0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.5); } 70% { box-shadow: 0 0 0 7px rgba(16, 185, 129, 0); }
  100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); } }
#ss-lang { height: var(--ss-nav-h); }
#ss-lang .wrap { display: flex !important; height: 100%; gap: 0 !important; flex-wrap: nowrap; }
#ss-lang label { margin: 0 !important; height: 100%; padding: 0 18px !important; border: none !important;
  border-left: 1px solid var(--ss-line) !important; border-radius: 0 !important; background: transparent !important;
  box-shadow: none !important; cursor: pointer; display: flex; align-items: center;
  font-family: var(--font-mono); letter-spacing: .15em; font-size: .6875rem; color: var(--ss-muted) !important;
  transition: color .15s, background-color .12s linear; }
#ss-lang label:hover { color: var(--ss-fg) !important; }
#ss-lang label.selected { background: var(--ss-invert-bg) !important; color: var(--ss-invert-fg) !important; }
#ss-lang label span { color: inherit !important; margin: 0 !important; }
#ss-lang input { position: absolute; opacity: 0; width: 0; height: 0; }
.ss-nav-actions { display: flex; height: var(--ss-nav-h); }
.ss-nav-cell { height: var(--ss-nav-h); display: flex; align-items: center; justify-content: center; padding: 0 18px;
  border: none; border-left: 1px solid var(--ss-line); background: transparent; color: var(--ss-muted);
  cursor: pointer; text-decoration: none !important; transition: color .15s, opacity .15s; }
.ss-nav-cell:hover { color: var(--ss-fg); }
.ss-theme-icon { width: 13px; height: 13px; border-radius: 50%; border: 1.5px solid currentColor;
  background: linear-gradient(90deg, currentColor 50%, transparent 50%); }
a.ss-cta { background: var(--ss-invert-bg); color: var(--ss-invert-fg) !important; font-weight: 700; letter-spacing: .12em;
  padding: 0 24px; }
a.ss-cta:hover { opacity: .8; color: var(--ss-invert-fg) !important; }
.ss-cta-short { display: none; }
a.ss-cta span { color: inherit !important; }

/* ---------- Hero and marquee. */
.ss-top { padding: 72px var(--ss-pad) 56px; }
.ss-top .hud-label { color: var(--ss-muted); margin-bottom: 18px; }
h1.ss-display { font-family: "Archivo", var(--font), sans-serif !important; font-weight: 620 !important;
  font-size: clamp(2.5rem, 5.2vw, 3.75rem) !important; letter-spacing: -0.035em !important; line-height: 1.02 !important;
  margin: 0 0 18px !important; color: var(--ss-fg) !important; max-width: 900px; }
h1.ss-display em { font-style: normal !important; color: var(--ss-danger) !important; }
.ss-top-sub { color: var(--ss-muted) !important; font-size: 1rem; max-width: 620px; margin: 0; }
.ss-marquee { display: flex; overflow: hidden; border-top: 1px solid var(--ss-line); border-bottom: 1px solid var(--ss-line);
  padding: 12px 0; }
.ss-marquee-track { flex-shrink: 0; min-width: 100%; display: flex; align-items: center; gap: 18px; padding-right: 18px;
  animation: ss-marquee 36s linear infinite; }
.ss-marquee:hover .ss-marquee-track { animation-play-state: paused; }
.ss-marquee .hud-label { color: var(--ss-muted); white-space: nowrap; }
.ss-marquee-sep { color: var(--ss-faint); font-family: var(--font-mono); font-size: .6875rem; }
@keyframes ss-marquee { 100% { transform: translate(-100%); } }

/* ---------- Tabs: nav-style cells, the open one inverted. */
.tabs { gap: 0 !important; }
.tab-wrapper { border-bottom: 1px solid var(--ss-line) !important; margin: 0 !important; padding: 0 !important; height: auto; }
div[role="tablist"] { counter-reset: ss-tab; gap: 0 !important; border-bottom: none !important; }
button[role="tab"] { counter-increment: ss-tab; height: 48px; margin: 0 !important; padding: 0 24px !important;
  border: none !important; border-right: 1px solid var(--ss-line) !important; border-radius: 0 !important;
  font-family: var(--font-mono) !important; text-transform: uppercase; letter-spacing: .15em;
  font-size: .6875rem !important; font-weight: 500 !important; color: var(--ss-muted) !important;
  background: transparent !important; transition: color .15s, background-color .12s linear; }
button[role="tab"]::before { content: "0" counter(ss-tab) " /"; color: var(--ss-faint); margin-right: 10px; }
button[role="tab"]::after { display: none !important; }
button[role="tab"]:hover { color: var(--ss-fg) !important; }
button[role="tab"].selected { background: var(--ss-invert-bg) !important; color: var(--ss-invert-fg) !important; }
button[role="tab"].selected::before { color: inherit; opacity: .55; }
.tabitem { padding: 0 !important; border: none !important; }
.tabitem > .column { padding: 0 var(--ss-pad) 48px !important; gap: 20px !important; }

/* ---------- Sticky section header ("01 / NAME"), with a drawn rule and tick marks. */
/* Gradio puts elem_classes on both the block and its inner element; only the block bleeds. */
.block.ss-hud-host { position: sticky !important; top: var(--ss-nav-h); z-index: 30;
  margin: 0 calc(-1 * var(--ss-pad)) !important; width: calc(100% + 2 * var(--ss-pad)) !important; max-width: none !important; }
.ss-hud { position: relative; border-bottom: 1px solid var(--ss-line);
  background: color-mix(in srgb, var(--ss-bg) 60%, transparent); backdrop-filter: blur(12px); }
.ss-hud-bar { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 12px var(--ss-pad); }
.ss-hud-bar .hud-label { color: var(--ss-muted); }
.ss-slash { margin: 0 8px; }
.ss-rule { position: absolute; left: 0; right: 0; top: 0; height: 1px; background: var(--ss-line); transform-origin: left; }
.ss-tick { position: absolute; width: 11px; height: 11px; top: -5px; pointer-events: none; z-index: 2; }
.ss-tick::before, .ss-tick::after { content: ""; position: absolute; background: var(--ss-line-strong); }
.ss-tick::before { width: 1px; top: 5px; bottom: 0; left: 5px; }
.ss-tick::after { height: 1px; top: 5px; left: 0; right: 0; }
.ss-tick-l { left: -6px; }
.ss-tick-r { right: -6px; }

/* The big tab name in the header (screens without the rail). It folds away once the
   header sticks under the nav, so the sticky bar stays slim while reading. */
.ss-hud-title { margin: 0 !important; padding: 0 var(--ss-pad) 14px; font-family: "Archivo", var(--font), sans-serif;
  font-weight: 620; font-size: 1.75rem; letter-spacing: -0.03em; line-height: 1.05; color: var(--ss-fg) !important;
  max-height: 3.5rem; overflow: hidden; transition: max-height .3s var(--ss-ease), opacity .25s, padding .3s var(--ss-ease); }
.ss-hud-host.ss-stuck .ss-hud-title { max-height: 0; opacity: 0; padding-bottom: 0; }
html.ss-rail-on .ss-hud-title { display: none; }
/* Overlay letters for the phone flip (demo/rail.js). */
.ss-flip { position: fixed; left: 0; top: 0; z-index: 60; pointer-events: none; white-space: nowrap;
  font-family: "Archivo", var(--font), sans-serif; font-weight: 620; letter-spacing: -0.03em; line-height: 1.05;
  color: var(--ss-fg); }
.ss-flip span { display: inline-block; white-space: pre; transform-origin: center; }
/* Tab ruler: ticks under the tab bar and a needle that slides to the open tab. */
.tab-wrapper { position: relative; }
.ss-tabruler { position: absolute; left: 0; right: 0; bottom: -1px; height: 7px; pointer-events: none;
  background: repeating-linear-gradient(90deg, var(--ss-line-strong) 0 1px, transparent 1px 8px);
  -webkit-mask-image: linear-gradient(to top, #000, transparent); mask-image: linear-gradient(to top, #000, transparent); }
.ss-tabneedle { position: absolute; bottom: -1px; height: 2px; background: var(--ss-accent); pointer-events: none;
  transition: left .5s var(--ss-ease), width .5s var(--ss-ease); }
html.ss-rail-on .ss-tabruler, html.ss-rail-on .ss-tabneedle { display: none; }
.ss-phone-only { display: none !important; }

/* ---------- Intros above each card. */
.ss-intro p { margin: 0 0 10px; color: var(--ss-muted); }
.ss-intro strong, .ss-intro .ss-hl-good, .ss-intro .ss-hl-bad, .ss-intro .ss-hl-warn { color: var(--ss-fg); }
.ss-intro .ss-fine { color: var(--ss-faint); font-size: .85rem; font-style: italic; }
.ss-intro a, .ss-tile a, .ss-note a { padding: 0 !important; margin: 0 !important; }
.ss-hl-good, .ss-hl-bad, .ss-hl-warn { font-weight: 600; }

/* ---------- The two-pane card: a 1px-gap grid, the gaps are the lines. */
.ss-card { border: 1px solid var(--ss-line) !important; background: var(--ss-line) !important; gap: 1px !important;
  flex-wrap: wrap; }
.ss-pane { padding: 24px !important; gap: 14px !important; background: var(--ss-bg) !important;
  justify-content: flex-start !important; }
.ss-card > .ss-pane + .ss-pane { background: var(--ss-sunken) !important; }
.ss-pane > * { flex: 0 0 auto !important; }
/* Buttons: mono, uppercase. Primary is a solid block; the others invert on hover. */
.ss-pane button.lg, #ss-footer button { font-family: var(--font-mono) !important; text-transform: uppercase;
  letter-spacing: .12em; font-size: .75rem !important; font-weight: 700 !important; min-height: 48px; }
button.primary { transition: opacity .15s !important; }
button.primary:hover { opacity: .8; }
button.secondary { border: 1px solid var(--ss-line-strong) !important;
  transition: background-color .12s linear, color .12s linear !important; }
button.secondary:hover { background: var(--ss-invert-bg) !important; color: var(--ss-invert-fg) !important; }

#ss-examples label > span, #ss-examples .label-wrap span { font-family: var(--font-mono); font-size: .6875rem;
  letter-spacing: .15em; text-transform: uppercase; color: var(--ss-muted); }

/* ---------- Callouts, key chips, counters. */
.ss-callout { border: 1px solid var(--ss-line); border-left: 3px solid var(--ss-line-strong); background: var(--ss-raised);
  padding: 10px 14px; margin: 0 0 10px; color: var(--ss-fg); }
.ss-c-good, .ss-c-bad, .ss-c-info { --ss-c: var(--ss-fg); }
.ss-c-warn { --ss-c: var(--ss-warn); }
.ss-kicker { font-family: var(--font-mono); font-size: .6875rem; font-weight: 500; letter-spacing: .15em;
  text-transform: uppercase; color: var(--ss-muted) !important; margin-bottom: 6px; }
.ss-hero .ss-kicker, .ss-tile.ss-c-warn .ss-kicker { color: var(--ss-c) !important; }
code.ss-key { font-family: var(--font-mono); font-size: .85em; font-weight: 600; padding: 1px 6px;
  border: 1px solid var(--ss-line-strong); background: var(--ss-raised); color: var(--ss-fg); white-space: nowrap; }
.ss-said { font-family: var(--font-mono); font-size: .8rem; color: var(--ss-muted); margin: 4px 0 0; }
.ss-said strong { color: var(--ss-fg); }
.ss-progress { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
.ss-progress span { font-family: var(--font-mono); font-size: .6875rem; font-weight: 500; letter-spacing: .15em;
  text-transform: uppercase; white-space: nowrap; color: var(--ss-fg); }
.ss-progress-bar { flex: 1; height: 1px; background: var(--ss-line-strong); }
.ss-progress-bar div { height: 100%; background: var(--ss-fg); transition: width .3s ease; }
.ss-final { font-family: "Archivo", var(--font), sans-serif !important; font-size: 2rem !important; font-weight: 620 !important;
  letter-spacing: -0.03em; margin: 0 0 8px !important; }
.ss-score { display: grid; grid-template-columns: 1fr 1fr; gap: 1px; background: var(--ss-line); border: 1px solid var(--ss-line); }
.ss-score div { padding: 10px 14px; display: flex; justify-content: space-between; align-items: baseline; background: var(--ss-bg); }
.ss-score span { font-family: var(--font-mono); font-size: .6875rem; letter-spacing: .15em; text-transform: uppercase;
  color: var(--ss-muted); }
.ss-score b { font-family: var(--font-mono); font-size: 1.1rem; }
.ss-score-big div { flex-direction: column; gap: 4px; padding: 16px; }
.ss-score-big b { font-family: "Archivo", var(--font), sans-serif; font-size: 2.6rem; font-weight: 620; line-height: 1; }

/* ---------- Stay safe page. */
.ss-safe { padding-top: 4px; }
.ss-hero { border: 1px solid var(--ss-line); border-left: 4px solid var(--ss-danger); background: var(--ss-danger-soft);
  padding: 32px; --ss-c: var(--ss-danger); }
.ss-hero h2 { font-family: "Archivo", var(--font), sans-serif !important; font-size: 2.4rem !important; font-weight: 620 !important;
  letter-spacing: -0.035em; line-height: 1.05 !important; margin: 4px 0 12px !important; color: var(--ss-fg) !important; }
.ss-hero p { font-size: 1.05rem; max-width: 760px; margin: 0; color: var(--ss-fg); }
.ss-hero strong { color: var(--ss-danger) !important; }
.ss-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1px; background: var(--ss-line);
  border: 1px solid var(--ss-line); margin-top: 20px; }
.ss-tile { position: relative; padding: 22px 24px; background: var(--ss-bg); color: var(--ss-fg); }
/* A bar grows along the top on hover; the danger card keeps its amber bar. */
.ss-tile::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 2px; background: var(--ss-c, var(--ss-fg));
  transform: scaleX(0); transform-origin: left; transition: transform .3s var(--ss-ease); }
.ss-tile:hover::before, .ss-tile.ss-c-warn::before { transform: scaleX(1); }
.ss-tile h3 { margin: 2px 0 8px !important; font-size: 1.12rem !important; font-weight: 650 !important; letter-spacing: -0.01em; }
.ss-tile p { margin: 0 0 8px; color: var(--ss-muted); }
.ss-tile p strong { color: var(--ss-fg); }

/* ---------- Footer. */
#ss-footer { border-top: 1px solid var(--ss-line); padding: 20px var(--ss-pad) 28px !important; gap: 0 !important; }
#ss-footer, #ss-footer p { font-size: .85rem; color: var(--ss-muted) !important; }

/* ---------- Verdict panels (check result and challenge reveal). */
.ss-verdict { border: 1px solid var(--ss-line); border-left: 3px solid var(--ss-v); background: var(--ss-v-soft);
  padding: 16px 18px; }
.ss-bad { --ss-v: var(--ss-danger); --ss-v-soft: var(--ss-danger-soft); }
.ss-good { --ss-v: var(--ss-accent); --ss-v-soft: var(--ss-accent-soft); }
.ss-warn { --ss-v: var(--ss-warn); --ss-v-soft: var(--ss-warn-soft); }
.ss-verdict-head { display: flex; align-items: center; gap: 10px; font-size: 1.2rem; font-weight: 700;
  letter-spacing: -0.01em; color: var(--ss-fg); margin-bottom: 8px; }
.ss-status { font-family: var(--font-mono); font-size: .6875rem; font-weight: 600; letter-spacing: .12em;
  padding: 2px 7px; color: var(--ss-bg); background: var(--ss-v); }
.ss-note { color: var(--ss-muted); margin: 6px 0; font-size: .9rem; }
.ss-reasons { margin: 4px 0 8px; padding-left: 18px; }
.ss-reasons li { margin: 3px 0; }
.ss-rows { border-top: 1px solid var(--ss-line); border-bottom: 1px solid var(--ss-line); margin: 10px 0; }
.ss-row { display: flex; justify-content: space-between; gap: 12px; padding: 7px 0; font-size: .92rem; }
.ss-row + .ss-row { border-top: 1px solid var(--ss-line); }
.ss-row span { color: var(--ss-muted); font-family: var(--font-mono); font-size: .75rem; letter-spacing: .1em; text-transform: uppercase; }
.ss-row .ss-yes { color: var(--ss-accent); }
.ss-row .ss-no { color: var(--ss-danger); }
.ss-explain { margin: 10px 0 0; padding-left: 12px; border-left: 2px solid var(--ss-line); color: var(--ss-fg); }
#game-scanner, #game-reveal, #check-scanner, #check-result { scroll-margin-top: 110px; }

/* ---------- The scan panel: a black terminal with a green line sweeping over the message. */
.ss-scan { background: #000; color: #fff; border: 1px solid #000; padding: 16px;
  font-family: var(--font-mono); font-size: 13px; line-height: 1.6; }
.dark .ss-scan { border-color: #2a2a2a; background: #050505; }
.ss-scan .ss-head, .ss-scan .ss-head span, .ss-scan .ss-log, .ss-scan .ss-log div { color: #e5e5e5 !important; }
.ss-scan .ss-head span:first-child { color: #34d399 !important; }
.ss-scan .ss-head span:last-child { color: #737373 !important; }
.ss-scan .ss-msg { color: #d4d4d4 !important; }
.ss-head { display: flex; justify-content: space-between; gap: 12px; font-weight: 600;
  letter-spacing: 0.04em; margin-bottom: 10px; }
.ss-bar { height: 3px; background: #1f1f1f; overflow: hidden; margin-bottom: 14px; }
.ss-bar div { height: 100%; background: #34d399; box-shadow: 0 0 10px rgba(52, 211, 153, 0.7); transition: width 0.4s ease; }
.ss-msg { position: relative; overflow: hidden; white-space: pre-wrap; word-break: break-word;
  background: #0a0a0a; border: 1px dashed #333; padding: 12px; margin-bottom: 14px; max-height: 240px; }
.ss-laser { position: absolute; left: 0; right: 0; height: 2px; top: 0; background: #34d399;
  box-shadow: 0 0 14px 4px rgba(52, 211, 153, 0.5); animation: ss-sweep 1.2s ease-in-out infinite alternate; }
.ss-done .ss-laser { display: none; }
.ss-log div { margin: 2px 0; }
.ss-idle .ss-log div { color: #737373 !important; }
.ss-scan .ss-ok { color: #34d399 !important; font-weight: 600; }
.ss-scan .ss-bad { color: #f87171 !important; font-weight: 600; }
.ss-scan .ss-amber { color: #fbbf24 !important; font-weight: 600; }
.ss-scan .ss-skip { color: #737373 !important; }
.ss-cursor { animation: ss-blink 0.7s steps(1) infinite; color: #34d399; }
@keyframes ss-sweep { from { top: 0; } to { top: calc(100% - 2px); } }
@keyframes ss-blink { 50% { opacity: 0; } }

/* ---------- Red flags highlighted in the message (both tabs). */
.ss-marked { border: 1px solid var(--ss-line); padding: 14px; background: var(--ss-bg); }
.ss-marked-title { font-family: var(--font-mono); font-size: .6875rem; letter-spacing: .15em; text-transform: uppercase;
  color: var(--ss-muted); margin-bottom: 8px; }
.ss-marked-text { white-space: pre-wrap; word-break: break-word; line-height: 1.9; color: var(--ss-fg); }
.ss-marked mark { background: var(--ss-danger-soft); color: inherit; border-bottom: 2px solid var(--ss-danger);
  padding: 1px 2px; }
.ss-marked .ss-tag { display: inline-block; margin-left: 4px; padding: 0 6px; background: var(--ss-danger);
  color: var(--ss-bg) !important; font-family: var(--font-mono); font-size: .68rem; line-height: 1.6;
  vertical-align: middle; }

/* ---------- Snow in the side gutters. */
#ss-snow-host { position: fixed !important; inset: 0; pointer-events: none; z-index: 0; margin: 0 !important; }
.ss-snow { position: fixed; inset: 3rem 0 0 0; pointer-events: none; color: var(--ss-faint); }
.ss-snow-side { position: absolute; top: 0; bottom: 0; width: max(1rem, (100% - 1280px) / 2); overflow: hidden; }
.ss-snow-left { left: 0; }
.ss-snow-right { right: 0; }
.ss-flake { position: absolute; top: -6px; width: var(--size); height: var(--size); border-radius: 50%;
  background: currentColor; animation: ss-fall var(--duration) var(--delay) linear infinite; }
@keyframes ss-fall { 100% { transform: translate3d(var(--drift), calc(100dvh + 6px), 0); } }

/* ---------- Reveal: blurred, a little low and transparent, then sharp. Classes are
   added by the script in HEAD, so without JavaScript everything simply shows. */
.ss-reveal.ss-pre { opacity: 0; transform: translateY(28px); filter: blur(8px); }
.ss-reveal.ss-pre.ss-in { opacity: 1; transform: none; filter: none;
  transition: opacity .9s var(--ss-ease), transform .9s var(--ss-ease), filter .9s var(--ss-ease);
  transition-delay: var(--ss-delay, 0s); }
.ss-hud.ss-pre .ss-rule { transform: scaleX(0); }
.ss-hud.ss-pre .ss-hud-bar { opacity: 0; transform: translateY(28px); filter: blur(8px); }
.ss-hud.ss-pre .ss-tick { transform: scale(0); opacity: 0; }
.ss-hud.ss-pre.ss-in .ss-rule { transform: none; transition: transform .7s cubic-bezier(0.25, 0.46, 0.45, 0.94); }
.ss-hud.ss-pre.ss-in .ss-hud-bar { opacity: 1; transform: none; filter: none;
  transition: opacity .9s var(--ss-ease) .15s, transform .9s var(--ss-ease) .15s, filter .9s var(--ss-ease) .15s; }
.ss-hud.ss-pre.ss-in .ss-tick { transform: none; opacity: 1; transition: transform .35s var(--ss-ease) .35s, opacity .35s var(--ss-ease) .35s; }
.ss-hud.ss-pre.ss-in .ss-tick-r { transition-delay: .41s; }

/* ---------- Phones. */
@media (max-width: 900px) {
  :root { --ss-pad: 16px; }
  /* The tool should start on the first screen: a shorter hero. */
  .ss-top { padding: 24px var(--ss-pad) 20px; }
  .ss-top .hud-label { margin-bottom: 10px; }
  h1.ss-display { font-size: 2.15rem !important; margin-bottom: 10px !important; }
  .ss-top-sub { font-size: .92rem; }
  .ss-marquee { padding: 9px 0; }
  .tabitem > .column { padding: 0 var(--ss-pad) 32px !important; gap: 16px !important; }
  /* Cards use the full screen width. */
  .ss-card { margin: 0 calc(-1 * var(--ss-pad)) !important; width: calc(100% + 2 * var(--ss-pad)) !important;
    max-width: none !important; border-left: none !important; border-right: none !important; }
  .ss-pane { --block-padding: 8px 10px; }
  .ss-pane > .row { flex-wrap: nowrap !important; gap: 10px !important; }
  .ss-pane > .row > button { min-width: 0 !important; flex: 1 1 0 !important; }
  /* On phones the result is under the message: the Next button follows the result. */
  .ss-phone-only { display: flex !important; }
  .ss-phone-only.hidden, .ss-phone-only[style*="display: none"] { display: none !important; }
  .ss-wide-only { display: none !important; }
  .ss-scan { font-size: 11.5px; padding: 12px; }
  .ss-head { letter-spacing: .02em; }
  .ss-msg { padding: 10px; max-height: 180px; }
  .ss-verdict { padding: 14px; }
  .ss-verdict-head { font-size: 1.08rem; flex-wrap: wrap; }
  .ss-row { flex-direction: column; gap: 2px; }
  .ss-score div { padding: 10px 12px; }
  #ss-footer { padding: 18px var(--ss-pad) 24px !important; }
  .ss-brand { padding: 0 var(--ss-pad); }
  .ss-nav-cell, #ss-lang label { padding: 0 12px !important; }
  a.ss-cta { padding: 0 12px; letter-spacing: .08em; }
  .ss-hud-tag { display: none; }
  .ss-pane { padding: 16px !important; }
  .ss-grid { grid-template-columns: 1fr; }
  .ss-hero { padding: 20px; }
  .ss-hero h2 { font-size: 1.7rem !important; }
  div[role="tablist"] { flex-wrap: nowrap !important; }
  button[role="tab"] { flex: 1 1 auto; padding: 0 10px !important; letter-spacing: .08em; }
  button[role="tab"]::before { display: none; }
  /* Gradio measures a hidden copy of the tabs to decide which ones overflow into a
     "more" menu; size that copy like the real tabs so all three stay visible. */
  .tab-container.visually-hidden button { padding: 0 10px !important; letter-spacing: .08em !important;
    font-family: var(--font-mono) !important; font-size: .6875rem !important; text-transform: uppercase; }
}
@media (max-width: 480px) {
  /* The nav must fit on one line in both languages: a short label for the button. */
  .ss-cta-long { display: none; }
  .ss-cta-short { display: inline; }
  a.ss-cta { font-size: .6rem; letter-spacing: .06em; padding: 0 10px; white-space: nowrap; }
  .ss-brand { padding: 0 12px; gap: 8px; }
  .ss-brand .hud-label { letter-spacing: .06em; white-space: nowrap; }
  .ss-nav-cell, #ss-lang label { padding: 0 10px !important; }
}
@media (max-width: 380px) {
  /* Small phones (320 to 380px): tighter tabs, and the same for Gradio's hidden measuring copy. */
  button[role="tab"], .tab-container.visually-hidden button { padding: 0 6px !important; letter-spacing: .03em !important;
    font-size: .62rem !important; }
  h1.ss-display { font-size: 1.9rem !important; }
}
/* Phones have no empty gutters: the dots would sit on the content, so no snow there. */
@media (max-width: 900px) { .ss-snow { display: none; } }

/* ---------- Tab rail (demo/rail.js): ruler on the right edge, tab names beside it.
   Desktop only; the script adds .ss-rail-on to <html> when it is shown. */
html.ss-rail-on .gradio-container { padding-right: 60px !important; }
#ss-rail-root { position: fixed; inset: 0; pointer-events: none; z-index: 40; }
.ss-rail { position: absolute; right: 0; top: calc(var(--ss-nav-h) + 12px); bottom: 12px; width: 60px;
  pointer-events: auto; cursor: pointer; }
.ss-rail-frost { position: absolute; inset: -12px 0; backdrop-filter: blur(6px);
  -webkit-mask-image: linear-gradient(to left, #000 40%, transparent); mask-image: linear-gradient(to left, #000 40%, transparent); }
.ss-rt { position: absolute; right: 0; width: 10px; height: 1px; background: var(--ss-fg); opacity: .4;
  transform-origin: right; transition: transform .3s var(--ss-ease);
  animation: ss-rt-in 1s var(--ss-ease) both; animation-delay: calc(.7s + var(--i) * .01s); }
.ss-rt-major { width: 20px; opacity: .8; }
.ss-rt.ss-stretch { transform: scaleX(1.6); }
@keyframes ss-rt-in { from { transform: scaleX(0); opacity: 0; } }
.ss-rt-label { position: absolute; right: 24px; transform: translateY(-50%); font-family: var(--font-mono);
  font-size: 10px; letter-spacing: .1em; color: var(--ss-fg); opacity: .5; }
.ss-rt-label { transition: opacity .3s; }
.ss-rt-label.ss-rt-label-hidden { opacity: 0; }
.ss-needle { position: absolute; left: 0; right: 0; height: 0; }
.ss-needle.ss-move { transition: top .6s var(--ss-ease); }
.ss-needle-line { position: absolute; right: 0; width: 34px; height: 2px; transform: translateY(-1px); background: var(--ss-accent); }
.ss-readout { position: absolute; right: 38px; top: 6px; display: inline-flex; font-family: var(--font-mono);
  font-size: 11px; font-weight: 600; color: var(--ss-accent); }
.ss-digits { height: 1em; line-height: 1; display: inline-flex; flex-direction: column; overflow: visible;
  transition: transform .28s cubic-bezier(.2, .9, .2, 1); }
.ss-readout { height: 1em; overflow: hidden; line-height: 1; }
.ss-digits > span { height: 1em; display: block; }
.ss-rw-layer { position: absolute; inset: 0; transition: opacity .4s var(--ss-ease); }
#ss-rail-root.ss-rail-quiet .ss-rw-layer { opacity: .1; }
.ss-rw { position: absolute; top: 0; right: 76px; transform-origin: right top; background: none; border: 0; padding: 0;
  font-family: "Archivo", var(--font), sans-serif; font-weight: 620; font-size: 34px; letter-spacing: -0.02em;
  line-height: 1; white-space: nowrap; color: var(--ss-fg); cursor: pointer; pointer-events: auto; }
.ss-rw.ss-move { transition: transform .5s var(--ss-ease), opacity .5s var(--ss-ease); }
.ss-rw-open { cursor: default; }
.ss-rl { display: inline-block; white-space: pre; transform-origin: center; }
#ss-rail-root.ss-rail-quiet .ss-rw { pointer-events: none; }

/* ---------- Reduced motion: no snow, no marquee, no reveals, no laser. */
@media (prefers-reduced-motion: reduce) {
  *, ::before, ::after { scroll-behavior: auto !important; transition-duration: .01ms !important;
    animation-duration: .01ms !important; animation-iteration-count: 1 !important; }
  .ss-snow { display: none; }
  .ss-marquee-track { animation: none; }
}
"""

# Reveal on scroll (IntersectionObserver + CSS, no animation library) and the
# theme toggle. Both are per-visitor conveniences; storage access is guarded.
SCRIPT = """
(() => {
  const reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduce && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const el = entry.target;
        io.unobserve(el);
        // Items in a grid arrive left to right: delay by horizontal position, at most 0.18s.
        const group = el.parentElement && el.parentElement.closest('.ss-grid');
        if (group) {
          const g = group.getBoundingClientRect(), r = el.getBoundingClientRect();
          if (g.width > 0) el.style.setProperty('--ss-delay', ((r.left - g.left) / g.width * 0.18).toFixed(3) + 's');
        }
        el.classList.add('ss-in');
      }
    }, { rootMargin: '0px 0px -12% 0px' });
    const prime = (el) => {
      if (el.dataset.ssPrimed) return;
      el.dataset.ssPrimed = '1';
      el.classList.add('ss-pre');
      io.observe(el);
    };
    const scan = () => document.querySelectorAll('.ss-reveal, .ss-hud, .ss-tile, .ss-hero').forEach((el) => {
      if (el.classList.contains('ss-tile') || el.classList.contains('ss-hero')) el.classList.add('ss-reveal');
      prime(el);
    });
    new MutationObserver(scan).observe(document.documentElement, { childList: true, subtree: true });
    document.addEventListener('DOMContentLoaded', scan);
  }

  // Gradio's dropdown has no placeholder option: add one, in the page's language.
  const hintExamples = () => {
    const input = document.querySelector('#ss-examples input');
    if (!input) return;
    const french = document.getElementById('ss-examples').textContent.includes('essayez');
    const hint = french ? 'Choisissez…' : 'Choose one…';
    if (input.placeholder !== hint) input.placeholder = hint;
  };
  new MutationObserver(hintExamples).observe(document.documentElement, { childList: true, subtree: true, characterData: true });

  // Theme toggle: cross-fade the colour tokens, remember the choice.
  document.addEventListener('click', (event) => {
    if (!event.target.closest('[data-ss-theme]')) return;
    const body = document.body;
    body.classList.add('ss-theme-anim');
    body.classList.toggle('dark');
    try { localStorage.setItem('ss-theme', body.classList.contains('dark') ? 'dark' : 'light'); } catch (e) {}
    setTimeout(() => body.classList.remove('ss-theme-anim'), 420);
  });
  window.addEventListener('load', () => {
    if (location.search.includes('__theme=')) return;
    let saved = null;
    try { saved = localStorage.getItem('ss-theme'); } catch (e) {}
    if (saved) setTimeout(() => document.body.classList.toggle('dark', saved === 'dark'), 60);
  });
})();
"""


# Loaded through <head> rather than css=: Gradio rewrites css= rules to sit
# inside its content area, which breaks the rules for the page itself and the
# phone layout.
HEAD = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500..700&display=swap">'
    f"<style>{CSS}</style><script>{SCRIPT}</script>"
    f"<script>{(HERE / 'rail.js').read_text()}</script>"
)


if __name__ == "__main__":
    demo.launch(theme=THEME, head=HEAD)
