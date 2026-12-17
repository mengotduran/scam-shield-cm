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
        "intro": (
            "# ScamShield CM\n"
            "Spot mobile money scams in MTN MoMo and Orange Money messages, in English and French."
        ),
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
        "intro": (
            "# ScamShield CM\n"
            "Repérez les arnaques mobile money dans les messages MTN MoMo et Orange Money, en français "
            "et en anglais."
        ),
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

LANGUAGES = {"English": "en", "Français": "fr"}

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

# Made-up examples for the check tab (fake names and numbers), one of each kind.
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


def switch_language(language: str, state: dict):
    lang = lang_code(language)
    t = TEXT[lang]
    return (
        t["intro"],
        gr.update(label=t["tab_game"]),
        intro_html(lang, "game"),
        *render_game(state, language),
        gr.update(label=t["tab_check"]),
        intro_html(lang, "check"),
        gr.update(label=t["label"], placeholder=t["placeholder"]),
        gr.update(value=t["button"]),
        "",  # clear the previous check result, which is in the other language
        gr.update(value=None, visible=False),
        idle_panel(lang, t["idle_check"]),
        gr.update(label=t["tab_safe"]),
        safe_html(lang),
        t["about"],
    )


# --- Page --------------------------------------------------------------------
# Black and white, thin borders, square corners: Inter for text and JetBrains
# Mono for the scan panel. Each tab is one wide card split in two: what you do
# on the left, what ScamShield does on the right. On phones the halves stack.

THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.neutral,
    secondary_hue=gr.themes.colors.neutral,
    neutral_hue=gr.themes.colors.neutral,
    radius_size=gr.themes.sizes.radius_none,
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
).set(
    body_background_fill="#ffffff",
    body_text_color="#000000",
    body_text_color_subdued="#525252",
    block_border_color="#e5e5e5",
    block_shadow="none",
    block_label_text_color="#525252",
    input_border_color="#000000",
    input_border_color_focus="#000000",
    input_shadow="none",
    input_shadow_focus="none",
    button_primary_background_fill="#000000",
    button_primary_background_fill_hover="#525252",
    button_primary_text_color="#ffffff",
    button_primary_border_color="#000000",
    button_secondary_background_fill="#ffffff",
    button_secondary_background_fill_hover="#f5f5f5",
    button_secondary_text_color="#000000",
    button_secondary_border_color="#000000",
    color_accent="#000000",
    color_accent_soft="#f5f5f5",
    body_background_fill_dark="#000000",
    body_text_color_dark="#ffffff",
    block_background_fill_dark="#000000",
    block_border_color_dark="#262626",
    input_background_fill_dark="#0a0a0a",
    input_border_color_dark="#a3a3a3",
    button_primary_background_fill_dark="#ffffff",
    button_primary_background_fill_hover_dark="#d4d4d4",
    button_primary_text_color_dark="#000000",
    button_primary_border_color_dark="#ffffff",
    button_secondary_background_fill_dark="#000000",
    button_secondary_background_fill_hover_dark="#171717",
    button_secondary_text_color_dark="#ffffff",
    button_secondary_border_color_dark="#ffffff",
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


# A small status line above the title.
EYEBROW = (
    '<div class="ss-eyebrow"><span class="ss-dot"></span>'
    f"RULES ENGINE V1 · {len(SCAN_STEPS)} CHECKS · MTN MOMO + ORANGE MONEY · EN / FR</div>"
)

en = TEXT["en"]
with gr.Blocks(title="ScamShield CM", analytics_enabled=False, fill_width=True) as demo:
    state = gr.State(new_game)

    with gr.Row(elem_id="ss-header", equal_height=False):
        with gr.Column(scale=4, min_width=300):
            gr.HTML(EYEBROW)
            intro = gr.Markdown(en["intro"])
        with gr.Column(scale=1, min_width=200, elem_id="ss-lang-col"):
            language = gr.Radio(
                list(LANGUAGES), value="English", show_label=False, container=False, elem_id="ss-lang"
            )

    with gr.Tab(en["tab_game"]) as game_tab:
        game_intro = gr.HTML(intro_html("en", "game"))
        with gr.Row(elem_classes="ss-card", equal_height=True):
            with gr.Column(elem_classes="ss-pane", min_width=420):
                progress = gr.HTML()
                card_text = gr.Textbox(show_label=False, lines=6, interactive=False)
                card_marked = gr.HTML(visible=False)
                with gr.Row():
                    real_button = gr.Button(en["real"], size="lg", elem_classes="ss-real")
                    fake_button = gr.Button(en["fake"], size="lg", elem_classes="ss-fake")
                next_button = gr.Button(en["next"], variant="primary", size="lg", visible=False)
                score = gr.HTML()
            with gr.Column(elem_classes="ss-pane", min_width=420):
                game_scanner = gr.HTML(idle_panel("en", en["idle_game"]), elem_id="game-scanner")
                reveal = gr.HTML(visible=False, elem_id="game-reveal")

    with gr.Tab(en["tab_check"]) as check_tab:
        check_intro = gr.HTML(intro_html("en", "check"))
        with gr.Row(elem_classes="ss-card", equal_height=True):
            with gr.Column(elem_classes="ss-pane", min_width=420):
                message = gr.Textbox(
                    label=en["label"], placeholder=en["placeholder"], lines=8, max_length=MAX_CHARS
                )
                button = gr.Button(en["button"], variant="primary", size="lg")
                gr.Examples(examples=EXAMPLES, inputs=message, cache_examples=False)
            with gr.Column(elem_classes="ss-pane", min_width=420):
                scanner = gr.HTML(idle_panel("en", en["idle_check"]), elem_id="check-scanner")
                result = gr.HTML(elem_id="check-result")
                marked = gr.HTML(visible=False)

    with gr.Tab(en["tab_safe"]) as safe_tab:
        safe_page = gr.HTML(safe_html("en"))

    with gr.Row(elem_id="ss-footer"):
        about = gr.Markdown(en["about"])

    game_view = [progress, card_text, real_button, fake_button, reveal, card_marked, next_button, score,
                 game_scanner]
    demo.load(start, inputs=language, outputs=[state, *game_view])
    # The scan panel is the progress display, so Gradio's own loading overlay is hidden.
    for guess_button, guess in [(real_button, guess_real), (fake_button, guess_fake)]:
        guess_button.click(
            guess, inputs=[state, language], outputs=[state, *game_view], show_progress="hidden"
        ).then(None, js=scroll_to("game-scanner", "game-reveal"))
    next_button.click(next_card, inputs=[state, language], outputs=[state, *game_view])

    button.click(
        scan, inputs=[message, language], outputs=[result, marked, scanner], show_progress="hidden"
    ).then(None, js=scroll_to("check-scanner", "check-result"))
    language.change(
        switch_language,
        inputs=[language, state],
        outputs=[intro, game_tab, game_intro, *game_view, check_tab, check_intro, message, button,
                 result, marked, scanner, safe_tab, safe_page, about],
    )


CSS = """
/* Colours. One accent (green) for "working / safe", red for danger, the rest
   black and white. Gradio adds .dark to <body> in dark mode. */
:root { --ss-fg: #0a0a0a; --ss-bg: #ffffff; --ss-muted: #525252; --ss-line: #e5e5e5; --ss-hover: #f5f5f5;
  --ss-accent: #059669; --ss-accent-soft: rgba(5, 150, 105, 0.08);
  --ss-danger: #dc2626; --ss-danger-soft: rgba(220, 38, 38, 0.07);
  --ss-warn: #b45309; --ss-warn-soft: rgba(217, 119, 6, 0.08); }
.dark { --ss-fg: #fafafa; --ss-bg: #000000; --ss-muted: #a3a3a3; --ss-line: #262626; --ss-hover: #141414;
  --ss-accent: #34d399; --ss-accent-soft: rgba(52, 211, 153, 0.08);
  --ss-danger: #f87171; --ss-danger-soft: rgba(248, 113, 113, 0.08);
  --ss-warn: #fbbf24; --ss-warn-soft: rgba(251, 191, 36, 0.08); }

/* Page width: use the screen, up to a comfortable reading width. */
.gradio-container { padding: 0 !important; }
.gradio-container .main.app { max-width: 1280px !important; margin: 0 auto !important; padding: 32px 40px !important; }
footer { display: none !important; }
a { color: var(--ss-accent) !important; }

/* Header */
#ss-header { align-items: flex-end; border-bottom: 1px solid var(--ss-fg); padding-bottom: 20px; margin-bottom: 12px; }
#ss-header h1 { font-size: 2.4rem; letter-spacing: -0.035em; line-height: 1.1; margin: 0 0 6px; }
#ss-header p { color: var(--ss-muted); margin: 0; }
.ss-eyebrow { font-family: var(--font-mono); font-size: 0.7rem; letter-spacing: 0.08em; color: var(--ss-muted);
  display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
.ss-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ss-accent); flex-shrink: 0;
  box-shadow: 0 0 0 0 var(--ss-accent); animation: ss-pulse 2s infinite; }
@keyframes ss-pulse { 0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.5); } 70% { box-shadow: 0 0 0 7px rgba(16, 185, 129, 0); }
  100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); } }
.ss-lead, .ss-lead p { color: var(--ss-muted); }

/* Language switch: a two-button segmented control. */
#ss-lang-col { align-items: flex-end; }
#ss-lang { background: transparent !important; border: none !important; padding: 0 !important;
  width: auto !important; margin-left: auto !important; }
#ss-lang .wrap { display: inline-flex !important; gap: 0 !important; border: 1px solid var(--ss-fg); flex-wrap: nowrap; }
#ss-lang label { margin: 0 !important; padding: 7px 16px !important; border: none !important; border-radius: 0 !important;
  background: transparent !important; box-shadow: none !important; cursor: pointer; color: var(--ss-muted) !important;
  font-family: var(--font-mono); font-size: 0.78rem; letter-spacing: 0.04em; transition: background 0.15s, color 0.15s; }
#ss-lang label + label { border-left: 1px solid var(--ss-fg) !important; }
#ss-lang label:hover { color: var(--ss-fg) !important; background: var(--ss-hover) !important; }
#ss-lang label.selected { background: var(--ss-fg) !important; color: var(--ss-bg) !important; }
#ss-lang label span { color: inherit !important; margin: 0 !important; }
#ss-lang input { position: absolute; opacity: 0; width: 0; height: 0; }

/* Tabs: a segmented control too, numbered 01 / 02, the open one filled. */
.tab-wrapper { border-bottom: none !important; margin-bottom: 6px; }
div[role="tablist"] { counter-reset: ss-tab; gap: 0 !important; border-bottom: none !important; }
button[role="tab"] { counter-increment: ss-tab; border: 1px solid var(--ss-fg) !important; border-radius: 0 !important;
  margin: 0 !important; padding: 10px 20px !important; font-weight: 500 !important; font-size: 0.95rem !important;
  color: var(--ss-muted) !important; background: transparent !important; transition: background 0.15s, color 0.15s; }
button[role="tab"] + button[role="tab"] { border-left: none !important; }
button[role="tab"]::before { content: "0" counter(ss-tab); font-family: var(--font-mono); font-size: 0.72rem;
  margin-right: 10px; color: var(--ss-accent); }
button[role="tab"]::after { display: none !important; }
button[role="tab"]:hover { color: var(--ss-fg) !important; background: var(--ss-hover) !important; }
button[role="tab"].selected { background: var(--ss-fg) !important; color: var(--ss-bg) !important; font-weight: 600 !important; }
button[role="tab"].selected::before { color: inherit; opacity: 0.55; }

/* The two-pane card. */
.ss-card { border: 1px solid var(--ss-fg); gap: 0 !important; flex-wrap: wrap; }
.ss-pane { padding: 24px !important; gap: 14px !important; }
.ss-card > .ss-pane + .ss-pane { border-left: 1px solid var(--ss-fg); background: var(--ss-hover); }
.ss-pane .html-container { padding: 0 !important; }
button { font-weight: 500 !important; }
button.secondary { border: 1px solid var(--ss-fg) !important; }
/* The panes stretch to the same height; the buttons shouldn't stretch with them. */
.ss-pane { justify-content: flex-start !important; }
.ss-pane > * { flex: 0 0 auto !important; }
/* Real and fake: a coloured square, and the colour on hover. */
.ss-real::before, .ss-fake::before { content: ""; width: 8px; height: 8px; margin-right: 10px; display: inline-block; }
.ss-real::before { background: var(--ss-accent); }
.ss-fake::before { background: var(--ss-danger); }
.ss-real:hover { border-color: var(--ss-accent) !important; background: var(--ss-accent-soft) !important; }
.ss-fake:hover { border-color: var(--ss-danger) !important; background: var(--ss-danger-soft) !important; }

#ss-footer { border-top: 1px solid var(--ss-line); margin-top: 24px; padding-top: 16px; font-size: 0.88rem; color: var(--ss-muted); }

@media (max-width: 900px) {
  .gradio-container .main.app { padding: 20px 16px !important; }
  .ss-card > .ss-pane + .ss-pane { border-left: none; border-top: 1px solid var(--ss-fg); }
  .ss-pane { padding: 16px !important; }
  #ss-header h1 { font-size: 1.9rem; }
  #ss-lang-col { align-items: flex-start; }
  #ss-lang { margin-left: 0 !important; }
  /* Three tabs must fit a phone: smaller, numbers hidden, and wrap if still too wide. */
  div[role="tablist"] { flex-wrap: wrap !important; }
  button[role="tab"] { flex: 1 1 auto; padding: 9px 10px !important; font-size: 0.85rem !important; }
  button[role="tab"]::before { display: none; }
  /* Gradio measures a hidden copy of the tabs to decide which ones overflow into a
     "more" menu; size that copy like the real tabs so all three stay visible. */
  .tab-container.visually-hidden button { padding: 9px 10px !important; font-size: 0.85rem !important; }
}

/* Gradio styles text inside HTML blocks (colours, heading sizes, link padding),
   so the rules below that must win are marked !important. */
.html-container { padding: 0 !important; }
.ss-intro a, .ss-tile a, .ss-note a { padding: 0 !important; margin: 0 !important; }

/* Text that needs attention: coloured words, callouts, key chips. */
.ss-hl-good { color: var(--ss-accent) !important; font-weight: 600; }
.ss-hl-bad { color: var(--ss-danger) !important; font-weight: 600; }
.ss-hl-warn { color: var(--ss-warn) !important; font-weight: 600; }
.ss-intro p { margin: 0 0 10px; color: var(--ss-fg); }
.ss-intro .ss-fine { color: var(--ss-muted); font-size: 0.85rem; font-style: italic; }
.ss-c-good { --ss-c: var(--ss-accent); --ss-c-soft: var(--ss-accent-soft); }
.ss-c-bad { --ss-c: var(--ss-danger); --ss-c-soft: var(--ss-danger-soft); }
.ss-c-warn { --ss-c: var(--ss-warn); --ss-c-soft: var(--ss-warn-soft); }
.ss-c-info { --ss-c: var(--ss-fg); --ss-c-soft: transparent; }
.ss-callout { border: 1px solid var(--ss-line); border-left: 3px solid var(--ss-c); background: var(--ss-c-soft);
  padding: 10px 14px; margin: 0 0 10px; color: var(--ss-fg); }
.ss-kicker { font-family: var(--font-mono); font-size: 0.68rem; font-weight: 600; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--ss-c, var(--ss-muted)) !important; margin-bottom: 4px; }
code.ss-key { font-family: var(--font-mono); font-size: 0.85em; font-weight: 600; padding: 1px 6px;
  border: 1px solid var(--ss-fg); background: var(--ss-bg); color: var(--ss-fg); white-space: nowrap; }
.ss-said { font-family: var(--font-mono); font-size: 0.82rem; color: var(--ss-muted); margin: 4px 0 0; }
.ss-said strong { color: var(--ss-fg); }

/* Card counter */
.ss-progress { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
.ss-progress span { font-family: var(--font-mono); font-size: 0.78rem; font-weight: 600; letter-spacing: 0.08em;
  text-transform: uppercase; white-space: nowrap; color: var(--ss-fg); }
.ss-progress-bar { flex: 1; height: 3px; background: var(--ss-line); }
.ss-progress-bar div { height: 100%; background: var(--ss-accent); transition: width 0.3s ease; }
.ss-final { font-size: 1.6rem !important; letter-spacing: -0.02em; margin: 0 0 8px !important; }

/* Stay safe page */
.ss-hero { border: 1px solid var(--ss-fg); border-left: 5px solid var(--ss-danger); background: var(--ss-danger-soft);
  padding: 28px 30px; --ss-c: var(--ss-danger); }
.ss-hero h2 { font-size: 2.1rem !important; font-weight: 700 !important; letter-spacing: -0.03em; line-height: 1.15 !important;
  margin: 6px 0 10px !important; color: var(--ss-fg) !important; }
.ss-hero p { font-size: 1.05rem; max-width: 760px; margin: 0; color: var(--ss-fg); }
.ss-hero strong { color: var(--ss-danger) !important; }
.ss-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }
.ss-tile { border: 1px solid var(--ss-line); border-top: 3px solid var(--ss-c); padding: 18px 20px;
  background: var(--ss-bg); color: var(--ss-fg); }
.ss-tile h3 { margin: 4px 0 8px !important; font-size: 1.1rem !important; font-weight: 700 !important; letter-spacing: -0.01em; }
.ss-tile p { margin: 0 0 8px; }
.ss-tile.ss-c-warn { background: var(--ss-warn-soft); }
@media (max-width: 900px) {
  .ss-grid { grid-template-columns: 1fr; }
  .ss-hero { padding: 20px; }
  .ss-hero h2 { font-size: 1.55rem !important; }
}

/* Verdict panels (check result and challenge reveal). */
.ss-verdict { border: 1px solid var(--ss-line); border-left: 3px solid var(--ss-v); background: var(--ss-v-soft);
  padding: 16px 18px; }
.ss-bad { --ss-v: var(--ss-danger); --ss-v-soft: var(--ss-danger-soft); }
.ss-good { --ss-v: var(--ss-accent); --ss-v-soft: var(--ss-accent-soft); }
.ss-warn { --ss-v: var(--ss-warn); --ss-v-soft: var(--ss-warn-soft); }
.ss-verdict-head { display: flex; align-items: center; gap: 10px; font-size: 1.2rem; font-weight: 700;
  letter-spacing: -0.01em; color: var(--ss-fg); margin-bottom: 8px; }
.ss-status { font-family: var(--font-mono); font-size: 0.68rem; font-weight: 600; letter-spacing: 0.08em;
  padding: 2px 7px; color: var(--ss-bg); background: var(--ss-v); }
.ss-note { color: var(--ss-muted); margin: 6px 0; font-size: 0.9rem; }
.ss-reasons { margin: 4px 0 8px; padding-left: 18px; }
.ss-reasons li { margin: 3px 0; }
.ss-rows { border-top: 1px solid var(--ss-line); border-bottom: 1px solid var(--ss-line); margin: 10px 0; }
.ss-row { display: flex; justify-content: space-between; gap: 12px; padding: 7px 0; font-size: 0.92rem; }
.ss-row + .ss-row { border-top: 1px solid var(--ss-line); }
.ss-row span { color: var(--ss-muted); font-family: var(--font-mono); font-size: 0.8rem; letter-spacing: 0.03em; }
.ss-row .ss-yes { color: var(--ss-accent); }
.ss-row .ss-no { color: var(--ss-danger); }
.ss-explain { margin: 10px 0 0; padding-left: 12px; border-left: 2px solid var(--ss-line); color: var(--ss-fg); }

/* Score counters. */
.ss-score { display: grid; grid-template-columns: 1fr 1fr; border: 1px solid var(--ss-fg); }
.ss-score div { padding: 10px 14px; display: flex; justify-content: space-between; align-items: baseline; }
.ss-score div + div { border-left: 1px solid var(--ss-fg); }
.ss-score span { font-family: var(--font-mono); font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase;
  color: var(--ss-muted); }
.ss-score b { font-family: var(--font-mono); font-size: 1.1rem; }
.ss-score-big div { flex-direction: column; gap: 4px; padding: 16px; }
.ss-score-big b { font-size: 2.2rem; line-height: 1; }

/* The scan panel: a black terminal with a green line sweeping over the message. */
.ss-scan { background: #000; color: #fff; border: 1px solid #000; padding: 16px;
  font-family: var(--font-mono); font-size: 13px; line-height: 1.6; }
.dark .ss-scan { border-color: #2a2a2a; background: #050505; }
/* Gradio styles text inside HTML blocks, so the colours are forced here. */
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

/* Red flags highlighted in the message (both tabs). */
.ss-marked { border: 1px solid var(--ss-line); padding: 14px; background: var(--ss-bg); }
.ss-marked-title { font-family: var(--font-mono); font-size: 0.7rem; letter-spacing: 0.08em; text-transform: uppercase;
  color: var(--ss-muted); margin-bottom: 8px; }
.ss-marked-text { white-space: pre-wrap; word-break: break-word; line-height: 1.9; color: var(--ss-fg); }
.ss-marked mark { background: var(--ss-danger-soft); color: inherit; border-bottom: 2px solid var(--ss-danger);
  padding: 1px 2px; }
.ss-marked .ss-tag { display: inline-block; margin-left: 4px; padding: 0 6px; background: var(--ss-danger);
  color: var(--ss-bg) !important; font-family: var(--font-mono); font-size: 0.68rem; line-height: 1.6;
  vertical-align: middle; }

@media (prefers-reduced-motion: reduce) { .ss-laser, .ss-cursor, .ss-dot { animation: none; } }
"""


# Loaded through <head> rather than css=: Gradio rewrites css= rules to sit
# inside its content area, which breaks the rules for the page itself and the
# phone layout.
HEAD = f"<style>{CSS}</style>"


if __name__ == "__main__":
    demo.launch(theme=THEME, head=HEAD)
