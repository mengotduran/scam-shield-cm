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
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "scamshield").exists():
    sys.path.insert(0, str(HERE.parent / "src"))

import gradio as gr  # noqa: E402

from challenge import CARDS  # noqa: E402
from scamshield import RULES, check, highlight  # noqa: E402
from scamshield.rules import anonymise_phones  # noqa: E402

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
            "Read each message and decide: is it a **real** MTN or Orange message, or a **fake** "
            "sent by a scammer? Then see if ScamShield did better than you.\n\n"
            "*All messages are made up, with invented names and numbers, but they copy real formats "
            "and real scam tricks.*"
        ),
        "progress": "Message {n} of {total}",
        "you_said": "You said: {guess}. ScamShield is checking...",
        "idle_game": "Make your guess. ScamShield scans the message after you.",
        "real": "✅ Real",
        "fake": "🚩 Fake",
        "next": "Next message",
        "again": "Play again",
        "it_was_real": "### It's REAL",
        "it_was_fake": "### It's FAKE",
        "you_right": "Right answer.",
        "you_wrong": "Wrong answer.",
        "model_said_fake": "ScamShield said **fake**",
        "model_said_real": "ScamShield said **real** (no red flags)",
        "model_right": "and it was right.",
        "model_wrong": "and it was wrong.",
        "red_flags": "**Red flags ScamShield found:**",
        "score": "**Score:** You {you}/{done} · ScamShield {model}/{done}",
        "final": "## Final score\nYou: **{you}/{total}** · ScamShield: **{model}/{total}**",
        "final_note": (
            "ScamShield v1 uses simple rules written from about 90 real messages. It catches the "
            "scam tricks it knows, and misses the ones it doesn't. Every new scam message people "
            f"share teaches it more: [share one anonymously]({COLLECTOR_URL})."
        ),
        # Check tab
        "tab_check": "Check a message",
        "check_intro": "Paste a suspicious SMS or WhatsApp message to check it for common scam red flags.",
        "label": "Message",
        "placeholder": "Paste the message here",
        "button": "Check",
        "empty": "Paste a message first.",
        "idle_check": "Paste a message and press Check.",
        "scam": "### ⚠️ Likely scam\nRed flags found:",
        "clean": (
            "### No red flags found\n"
            "That doesn't prove it's safe: this first version only knows a few types of scam."
        ),
        "highlight_label": "Where the red flags are",
        # Footer
        "tips": (
            "**Stay safe**\n"
            "- Never share your PIN or a code you receive, with anyone.\n"
            "- MTN and Orange never contact you from a personal number.\n"
            "- To see if money really arrived, dial *126# (MTN) or #150# (Orange). "
            "Don't trust the SMS alone."
        ),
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
            "Lisez chaque message et décidez : est-ce un **vrai** message MTN ou Orange, ou un **faux** "
            "envoyé par un escroc ? Puis voyez si ScamShield a fait mieux que vous.\n\n"
            "*Tous les messages sont inventés, avec de faux noms et numéros, mais ils copient de vrais "
            "formats et de vraies techniques d'arnaque.*"
        ),
        "progress": "Message {n} sur {total}",
        "you_said": "Votre réponse : {guess}. ScamShield vérifie...",
        "idle_game": "Faites votre choix. ScamShield analyse le message après vous.",
        "real": "✅ Vrai",
        "fake": "🚩 Faux",
        "next": "Message suivant",
        "again": "Rejouer",
        "it_was_real": "### C'est un VRAI message",
        "it_was_fake": "### C'est un FAUX message",
        "you_right": "Bonne réponse.",
        "you_wrong": "Mauvaise réponse.",
        "model_said_fake": "ScamShield a dit **faux**",
        "model_said_real": "ScamShield a dit **vrai** (aucun signe d'alerte)",
        "model_right": "et il avait raison.",
        "model_wrong": "et il s'est trompé.",
        "red_flags": "**Signes d'alerte trouvés par ScamShield :**",
        "score": "**Score :** Vous {you}/{done} · ScamShield {model}/{done}",
        "final": "## Score final\nVous : **{you}/{total}** · ScamShield : **{model}/{total}**",
        "final_note": (
            "ScamShield v1 utilise des règles simples écrites à partir d'environ 90 vrais messages. Il "
            "repère les arnaques qu'il connaît et manque les autres. Chaque nouveau message d'arnaque "
            f"partagé l'aide à apprendre : [partagez-en un anonymement]({COLLECTOR_URL})."
        ),
        "tab_check": "Vérifier un message",
        "check_intro": (
            "Collez un SMS ou un message WhatsApp suspect pour y chercher les signes d'arnaque "
            "les plus courants."
        ),
        "label": "Message",
        "placeholder": "Collez le message ici",
        "button": "Vérifier",
        "empty": "Collez d'abord un message.",
        "idle_check": "Collez un message et appuyez sur Vérifier.",
        "scam": "### ⚠️ Arnaque probable\nSignes d'alerte trouvés :",
        "clean": (
            "### Aucun signe d'alerte trouvé\n"
            "Cela ne prouve pas que le message est sûr : cette première version ne connaît que "
            "quelques types d'arnaque."
        ),
        "highlight_label": "Où sont les signes d'alerte",
        "tips": (
            "**Restez prudent**\n"
            "- Ne partagez jamais votre code PIN ni un code reçu, avec personne.\n"
            "- MTN et Orange ne vous contactent jamais depuis un numéro personnel.\n"
            "- Pour savoir si de l'argent est vraiment arrivé, composez *126# (MTN) ou #150# (Orange). "
            "Ne vous fiez pas au SMS seul."
        ),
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

# Short tags shown on the highlighted words, per rule: (English, French).
RULE_TAGS = {
    "asks_to_send_back": ("send it back", "renvoyer"),
    "asks_for_secret": ("asks for a code", "demande un code"),
    "says_you_already_won": ("'you won'", "« vous avez gagné »"),
    "call_a_phone_number": ("call a number", "appeler un numéro"),
    "unofficial_link": ("fake link", "faux lien"),
    "broken_receipt": ("fake receipt", "faux reçu"),
}

# Made-up examples for the check tab (fake names and numbers), one of each kind.
EXAMPLES = [
    ["Vous avez gagné 2 000 000 FCFA au tirage MoMo ! Contactez le service promotion au 600 00 00 01 "
     "pour retirer votre prime."],
    ["MobileMoney\nYou have received 50000 XAF from JOHN DOE (600000002) on your mobile money account "
     "at 2026-12-10 Message from sender: Your new balance: 61,200 XAF. Financial Transaction Id: 12345678901."],
    ["Abeg I don send 15000 for your number by mistake, sen am back quick"],
    ["Transfert de 1000 FCFA effectue avec succes a JEAN DUPONT (237600000003) le 2026-12-14 14:59:55. "
     "FRAIS 6 FCFA. transaction Id: 12345678901. Nouveau solde est: 4428 FCFA."],
]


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


def reasons_list(verdict, lang: str) -> str:
    return "\n".join(f"- {rule.reason_fr if lang == 'fr' else rule.reason}" for rule in verdict.reasons)


# --- Check a message ---------------------------------------------------------
# The check itself takes a millisecond. The scan animation runs the rules one
# at a time and shows each real result as it comes, so what the visitor sees is
# what ScamShield actually does, just slowed down enough to follow.

STEP_SECONDS = 0.45

# What each rule looks for, shown as a scan step: (English, French).
SCAN_STEPS = {
    "asks_to_send_back": ("Looking for 'send it back' requests", "Recherche de demandes de renvoi"),
    "asks_for_secret": ("Looking for requests for a code or PIN", "Recherche de demandes de code ou PIN"),
    "says_you_already_won": ("Looking for fake prizes", "Recherche de faux gains"),
    "call_a_phone_number": ("Checking phone numbers", "Vérification des numéros"),
    "unofficial_link": ("Checking links", "Vérification des liens"),
    "broken_receipt": ("Comparing with the real MTN receipt format", "Comparaison avec le vrai reçu MTN"),
}
SCAN_TEXT = {
    "en": {"ready": "READY", "scanning": "SCANNING", "done": "SCAN COMPLETE", "ok": "OK", "found": "FOUND",
           "flags": "{n} RED FLAG(S)", "none": "NO RED FLAGS"},
    "fr": {"ready": "PRÊT", "scanning": "ANALYSE EN COURS", "done": "ANALYSE TERMINÉE", "ok": "OK", "found": "TROUVÉ",
           "flags": "{n} SIGNE(S) D'ALERTE", "none": "AUCUN SIGNE D'ALERTE"},
}
PREVIEW_CHARS = 400


def scanner_html(message: str, lang: str, results: list[bool], finished: bool) -> str:
    """The scan panel: the message with a moving scan line, a progress bar and
    one log line per rule. `results` holds the rules checked so far (True =
    red flag found). Once finished, the message is left out: the page shows it
    below with the red flags marked."""
    words = SCAN_TEXT[lang]
    index = 0 if lang == "en" else 1
    percent = round(100 * len(results) / len(RULES))
    if finished:
        found = sum(results)
        title = f"{words['done']}: {words['flags'].format(n=found) if found else words['none']}"
    else:
        title = f"{words['scanning']}..."

    lines = []
    for rule, flagged in zip(RULES, results):
        status = f'<b class="ss-bad">{words["found"]}</b>' if flagged else f'<b class="ss-ok">{words["ok"]}</b>'
        lines.append(f"<div>&gt; {SCAN_STEPS[rule.name][index]} ... {status}</div>")
    if not finished:
        current = RULES[len(results)]
        lines.append(f'<div>&gt; {SCAN_STEPS[current.name][index]} ...<span class="ss-cursor">_</span></div>')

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
    """The scan panel frame by frame, as (html, finished): one rule per step,
    then the finished panel."""
    anonymised = anonymise_phones(message)  # the rules see what check() gives them
    results: list[bool] = []
    for rule in RULES:
        yield scanner_html(message, lang, results, False), False
        time.sleep(STEP_SECONDS)
        results.append(rule.check(anonymised))
    yield scanner_html(message, lang, results, True), True


def finished_scan(message: str, lang: str) -> str:
    """The finished panel straight away, without the animation."""
    anonymised = anonymise_phones(message)
    return scanner_html(message, lang, [rule.check(anonymised) for rule in RULES], True)




def run_check(message: str, language: str):
    lang = lang_code(language)
    t = TEXT[lang]
    if not message or not message.strip():
        return t["empty"], gr.update(value=None, visible=False)
    message = message[:MAX_CHARS]
    verdict = check(message)
    if not verdict.is_scam:
        return t["clean"], gr.update(value=None, visible=False)
    result = f"{t['scam']}\n\n{reasons_list(verdict, lang)}"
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
#   guess  None while the visitor is deciding, then True (fake) or False (real)
#   you, model  points so far


def new_game() -> dict:
    order = list(range(len(CARDS)))
    random.shuffle(order)
    return {"order": order, "pos": 0, "guess": None, "you": 0, "model": 0}


def render_game(state: dict, language: str):
    """Everything the challenge tab shows, worked out from the state."""
    lang = lang_code(language)
    t = TEXT[lang]
    total = len(state["order"])

    if state["pos"] >= total:  # game over
        final = t["final"].format(you=state["you"], model=state["model"], total=total)
        return (
            f"{final}\n\n{t['final_note']}",
            gr.update(visible=False),  # message
            gr.update(visible=False),  # real button
            gr.update(visible=False),  # fake button
            gr.update(value="", visible=False),  # reveal
            gr.update(value=None, visible=False),  # highlighted message
            gr.update(value=t["again"], visible=True),  # next / again button
            "",  # score
            gr.update(value="", visible=False),  # scan panel
        )

    card = CARDS[state["order"][state["pos"]]]
    progress = t["progress"].format(n=state["pos"] + 1, total=total)
    answered = state["guess"] is not None
    done = state["pos"] + (1 if answered else 0)
    score = t["score"].format(you=state["you"], model=state["model"], done=done) if done else ""

    if not answered:
        return (
            f"### {progress}",
            gr.update(value=card.text, visible=True),
            gr.update(value=t["real"], visible=True),
            gr.update(value=t["fake"], visible=True),
            gr.update(value="", visible=False),
            gr.update(value=None, visible=False),
            gr.update(visible=False),
            score,
            gr.update(value=idle_panel(lang, t["idle_game"]), visible=True),
        )

    verdict = check(card.text)
    lines = [
        t["it_was_fake"] if card.is_scam else t["it_was_real"],
        t["you_right"] if state["guess"] == card.is_scam else t["you_wrong"],
        (t["model_said_fake"] if verdict.is_scam else t["model_said_real"])
        + " "
        + (t["model_right"] if verdict.is_scam == card.is_scam else t["model_wrong"]),
    ]
    if verdict.is_scam:
        lines.append(f"{t['red_flags']}\n{reasons_list(verdict, lang)}")
    lines.append(f"> {card.explain_fr if lang == 'fr' else card.explain_en}")
    return (
        f"### {progress}",
        gr.update(visible=False),  # swap the plain message for the highlighted one
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(value="\n\n".join(lines), visible=True),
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
    progress = t["progress"].format(n=state["pos"] + 1, total=len(state["order"]))
    said = t["you_said"].format(guess=t["fake"] if says_fake else t["real"])
    # The score so far, without this card, so the scan doesn't give the answer away.
    score = t["score"].format(you=state["you"], model=state["model"], done=state["pos"]) if state["pos"] else ""

    state = {**state, "guess": says_fake}
    state["you"] += says_fake == card.is_scam
    state["model"] += check(card.text).is_scam == card.is_scam

    hidden = gr.update(visible=False)
    for frame, finished in scan_frames(card.text, lang):
        if finished:
            break  # the reveal below shows the finished panel
        yield (
            state,
            f"### {progress}\n{said}",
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
        t["game_intro"],
        *render_game(state, language),
        gr.update(label=t["tab_check"]),
        t["check_intro"],
        gr.update(label=t["label"], placeholder=t["placeholder"]),
        gr.update(value=t["button"]),
        "",  # clear the previous check result, which is in the other language
        gr.update(value=None, visible=False),
        idle_panel(lang, t["idle_check"]),
        t["tips"],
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


en = TEXT["en"]
with gr.Blocks(title="ScamShield CM", analytics_enabled=False, fill_width=True) as demo:
    state = gr.State(new_game)

    with gr.Row(elem_id="ss-header", equal_height=False):
        with gr.Column(scale=4, min_width=300):
            intro = gr.Markdown(en["intro"])
        with gr.Column(scale=1, min_width=220):
            language = gr.Radio(list(LANGUAGES), value="English", label="Language / Langue")

    with gr.Tab(en["tab_game"]) as game_tab:
        game_intro = gr.Markdown(en["game_intro"], elem_classes="ss-lead")
        with gr.Row(elem_classes="ss-card", equal_height=True):
            with gr.Column(elem_classes="ss-pane", min_width=420):
                progress = gr.Markdown()
                card_text = gr.Textbox(show_label=False, lines=6, interactive=False)
                card_marked = gr.HTML(visible=False)
                with gr.Row():
                    real_button = gr.Button(en["real"], size="lg")
                    fake_button = gr.Button(en["fake"], size="lg")
                next_button = gr.Button(en["next"], variant="primary", size="lg", visible=False)
                score = gr.Markdown()
            with gr.Column(elem_classes="ss-pane", min_width=420):
                game_scanner = gr.HTML(idle_panel("en", en["idle_game"]), elem_id="game-scanner")
                reveal = gr.Markdown(visible=False, elem_id="game-reveal")

    with gr.Tab(en["tab_check"]) as check_tab:
        check_intro = gr.Markdown(en["check_intro"], elem_classes="ss-lead")
        with gr.Row(elem_classes="ss-card", equal_height=True):
            with gr.Column(elem_classes="ss-pane", min_width=420):
                message = gr.Textbox(
                    label=en["label"], placeholder=en["placeholder"], lines=8, max_length=MAX_CHARS
                )
                button = gr.Button(en["button"], variant="primary", size="lg")
                gr.Examples(examples=EXAMPLES, inputs=message, cache_examples=False)
            with gr.Column(elem_classes="ss-pane", min_width=420):
                scanner = gr.HTML(idle_panel("en", en["idle_check"]), elem_id="check-scanner")
                result = gr.Markdown(elem_id="check-result")
                marked = gr.HTML(visible=False)

    with gr.Row(elem_id="ss-footer", equal_height=False):
        with gr.Column(min_width=300):
            tips = gr.Markdown(en["tips"])
        with gr.Column(min_width=300):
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
                 result, marked, scanner, tips, about],
    )


CSS = """
/* Page width: use the screen, up to a comfortable reading width. */
.gradio-container { padding: 0 !important; }
.gradio-container .main.app { max-width: 1280px !important; margin: 0 auto !important; padding: 32px 40px !important; }
footer { display: none !important; }

#ss-header { align-items: flex-end; border-bottom: 1px solid var(--body-text-color); padding-bottom: 20px;
  margin-bottom: 8px; }
#ss-header h1 { font-size: 2.2rem; letter-spacing: -0.03em; line-height: 1.15; margin: 0 0 6px; }
#ss-header p { color: var(--body-text-color-subdued); margin: 0; }
.ss-lead { color: var(--body-text-color-subdued); }

/* Tabs: plain text, the selected one underlined in black. */
button[role="tab"] { font-weight: 500; font-size: 0.95rem; }
button[role="tab"][aria-selected="true"] { font-weight: 600; color: var(--body-text-color) !important; }

/* The two-pane card. */
.ss-card { border: 1px solid var(--body-text-color); gap: 0 !important; flex-wrap: wrap; }
.ss-pane { padding: 24px !important; gap: 14px !important; }
.ss-card > .ss-pane + .ss-pane { border-left: 1px solid var(--body-text-color); }
@media (max-width: 900px) {
  .gradio-container .main.app { padding: 20px 16px !important; }
  .ss-card > .ss-pane + .ss-pane { border-left: none; border-top: 1px solid var(--body-text-color); }
  .ss-pane { padding: 16px !important; }
  #ss-header h1 { font-size: 1.8rem; }
}
button { font-weight: 500 !important; }
button.secondary { border: 1px solid var(--body-text-color) !important; }

#ss-footer { border-top: 1px solid var(--border-color-primary); margin-top: 24px; padding-top: 16px;
  font-size: 0.88rem; color: var(--body-text-color-subdued); }

/* Gradio pads HTML blocks; the scan panel and the marked message use the full pane width. */
.ss-pane .html-container { padding: 0 !important; }

/* The scan panel: a black terminal with a white line sweeping over the message. */
.ss-scan { background: #000; color: #fff; border: 1px solid #000; padding: 16px;
  font-family: var(--font-mono); font-size: 13px; line-height: 1.6; }
.dark .ss-scan { border-color: #404040; }
/* Gradio styles text inside HTML blocks, so the colours are forced here. */
.ss-scan .ss-head, .ss-scan .ss-head span, .ss-scan .ss-log, .ss-scan .ss-log div { color: #fff !important; }
.ss-scan .ss-head span:last-child { color: #a3a3a3 !important; }
.ss-scan .ss-msg { color: #d4d4d4 !important; }
.ss-head { display: flex; justify-content: space-between; gap: 12px; font-weight: 600;
  letter-spacing: 0.04em; margin-bottom: 10px; }
.ss-bar { height: 4px; background: #262626; overflow: hidden; margin-bottom: 14px; }
.ss-bar div { height: 100%; background: #fff; transition: width 0.4s ease; }
.ss-msg { position: relative; overflow: hidden; white-space: pre-wrap; word-break: break-word;
  background: #0a0a0a; border: 1px dashed #404040; padding: 12px; margin-bottom: 14px; max-height: 240px; }
.ss-laser { position: absolute; left: 0; right: 0; height: 2px; top: 0; background: #fff;
  box-shadow: 0 0 14px 4px rgba(255, 255, 255, 0.55); animation: ss-sweep 1.2s ease-in-out infinite alternate; }
.ss-done .ss-laser { display: none; }
.ss-log div { margin: 2px 0; }
.ss-idle .ss-log div { color: #a3a3a3 !important; }
.ss-scan .ss-ok { color: #a3a3a3 !important; font-weight: 600; }
.ss-scan .ss-bad { color: #ff4d4f !important; font-weight: 600; }
.ss-cursor { animation: ss-blink 0.7s steps(1) infinite; }
@keyframes ss-sweep { from { top: 0; } to { top: calc(100% - 2px); } }
@keyframes ss-blink { 50% { opacity: 0; } }

/* Red flags highlighted in the message (both tabs). */
.ss-marked { border: 1px solid var(--border-color-primary); padding: 14px; }
.ss-marked-title { font-size: 0.72rem; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;
  color: var(--body-text-color-subdued); margin-bottom: 8px; }
.ss-marked-text { white-space: pre-wrap; word-break: break-word; line-height: 1.9;
  color: var(--body-text-color); }
.ss-marked mark { background: rgba(255, 77, 79, 0.16); color: inherit; border-bottom: 2px solid #e5484d;
  padding: 1px 2px; }
.ss-marked .ss-tag { display: inline-block; margin-left: 4px; padding: 0 6px; background: #e5484d;
  color: #fff !important; font-family: var(--font-mono); font-size: 0.7rem; line-height: 1.6;
  vertical-align: middle; }

@media (prefers-reduced-motion: reduce) { .ss-laser, .ss-cursor { animation: none; } }
"""


# Loaded through <head> rather than css=: Gradio rewrites css= rules to sit
# inside its content area, which breaks the rules for the page itself and the
# phone layout.
HEAD = f"<style>{CSS}</style>"


if __name__ == "__main__":
    demo.launch(theme=THEME, head=HEAD)
