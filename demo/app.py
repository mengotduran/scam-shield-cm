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
    "en": {"scanning": "SCANNING", "done": "SCAN COMPLETE", "ok": "OK", "found": "FOUND",
           "flags": "{n} RED FLAG(S)", "none": "NO RED FLAGS"},
    "fr": {"scanning": "ANALYSE EN COURS", "done": "ANALYSE TERMINÉE", "ok": "OK", "found": "TROUVÉ",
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
        yield (*run_check(message, language), gr.update(value="", visible=False))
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
            gr.update(value="", visible=False),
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
            hidden,  # message (the scan panel shows it)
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
    t = TEXT[lang_code(language)]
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
        gr.update(value="", visible=False),
        t["tips"],
        t["about"],
    )


en = TEXT["en"]
with gr.Blocks(title="ScamShield CM", analytics_enabled=False) as demo:
    state = gr.State(new_game)
    language = gr.Radio(list(LANGUAGES), value="English", label="Language / Langue")
    intro = gr.Markdown(en["intro"])

    with gr.Tab(en["tab_game"]) as game_tab:
        game_intro = gr.Markdown(en["game_intro"])
        progress = gr.Markdown()
        card_text = gr.Textbox(show_label=False, lines=5, interactive=False)
        with gr.Row():
            real_button = gr.Button(en["real"], size="lg")
            fake_button = gr.Button(en["fake"], variant="stop", size="lg")
        game_scanner = gr.HTML(visible=False, elem_id="game-scanner")
        card_marked = gr.HTML(visible=False)
        reveal = gr.Markdown(visible=False)
        next_button = gr.Button(en["next"], variant="primary", visible=False)
        score = gr.Markdown()

    with gr.Tab(en["tab_check"]) as check_tab:
        check_intro = gr.Markdown(en["check_intro"])
        message = gr.Textbox(label=en["label"], placeholder=en["placeholder"], lines=6, max_length=MAX_CHARS)
        button = gr.Button(en["button"], variant="primary")
        scanner = gr.HTML(visible=False)
        result = gr.Markdown(elem_id="check-result")
        marked = gr.HTML(visible=False)
        gr.Examples(examples=EXAMPLES, inputs=message, cache_examples=False)

    tips = gr.Markdown(en["tips"])
    about = gr.Markdown(en["about"])

    game_view = [progress, card_text, real_button, fake_button, reveal, card_marked, next_button, score,
                 game_scanner]
    demo.load(start, inputs=language, outputs=[state, *game_view])
    # After the scan, scroll so the results start at the top of the screen.
    scroll_to_scan = "() => document.getElementById('game-scanner').scrollIntoView({behavior: 'smooth'})"
    for guess_button, guess in [(real_button, guess_real), (fake_button, guess_fake)]:
        guess_button.click(
            guess, inputs=[state, language], outputs=[state, *game_view], show_progress="hidden"
        ).then(None, js=scroll_to_scan)
    next_button.click(next_card, inputs=[state, language], outputs=[state, *game_view])

    # The scan panel is the progress display, so Gradio's own loading overlay is hidden.
    # When the scan finishes, the page scrolls down to the verdict.
    button.click(
        scan, inputs=[message, language], outputs=[result, marked, scanner], show_progress="hidden"
    ).then(None, js="() => document.getElementById('check-result').scrollIntoView({behavior: 'smooth'})")
    language.change(
        switch_language,
        inputs=[language, state],
        outputs=[intro, game_tab, game_intro, *game_view, check_tab, check_intro, message, button,
                 result, marked, scanner, tips, about],
    )


# The scan panel: a dark "terminal" with a green line sweeping over the message.
CSS = """
.ss-scan { background: #07110c; color: #3dff8f; border: 1px solid #1f6b43; border-radius: 10px;
  padding: 14px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px;
  box-shadow: 0 0 18px rgba(61, 255, 143, 0.15); }
/* Gradio styles text inside HTML blocks, so the colours are forced here. */
.ss-scan .ss-head, .ss-scan .ss-log, .ss-scan .ss-log div { color: #3dff8f !important; }
.ss-scan .ss-msg { color: #a6f5c8 !important; }
.ss-scan .ss-head span { color: #3dff8f !important; }
.ss-head { display: flex; justify-content: space-between; gap: 12px; font-weight: 700;
  letter-spacing: 0.06em; margin-bottom: 8px; }
.ss-bar { height: 6px; background: #12301f; border-radius: 3px; overflow: hidden; margin-bottom: 12px; }
.ss-bar div { height: 100%; background: #3dff8f; box-shadow: 0 0 8px #3dff8f; transition: width 0.4s ease; }
.ss-msg { position: relative; overflow: hidden; white-space: pre-wrap; word-break: break-word;
  color: #a6f5c8; background: #0b1912; border: 1px dashed #1f6b43; border-radius: 6px; padding: 10px;
  margin-bottom: 12px; max-height: 220px; }
.ss-laser { position: absolute; left: 0; right: 0; height: 3px; top: 0; background: #3dff8f;
  box-shadow: 0 0 12px 4px rgba(61, 255, 143, 0.6); animation: ss-sweep 1.2s ease-in-out infinite alternate; }
.ss-done .ss-laser { display: none; }
.ss-log div { margin: 2px 0; }
.ss-scan .ss-ok { color: #3dff8f !important; }
.ss-scan .ss-bad { color: #ff5c5c !important; text-shadow: 0 0 6px rgba(255, 92, 92, 0.7); }
.ss-cursor { animation: ss-blink 0.7s steps(1) infinite; }
@keyframes ss-sweep { from { top: 0; } to { top: calc(100% - 3px); } }
@keyframes ss-blink { 50% { opacity: 0; } }
/* Red flags highlighted in the message (both tabs). */
.ss-marked { border: 1px solid var(--border-color-primary); border-radius: 8px; padding: 12px;
  background: var(--block-background-fill); }
.ss-marked-title { font-size: 13px; font-weight: 600; opacity: 0.75; margin-bottom: 6px; }
.ss-marked-text { white-space: pre-wrap; word-break: break-word; line-height: 1.9;
  color: var(--body-text-color); }
.ss-marked mark { background: rgba(229, 72, 77, 0.18); color: inherit; border-bottom: 2px solid #e5484d;
  border-radius: 3px; padding: 1px 2px; }
.ss-marked .ss-tag { display: inline-block; margin-left: 4px; padding: 0 5px; border-radius: 4px;
  background: #e5484d; color: #fff !important; font-size: 10px; font-weight: 700; line-height: 1.6;
  vertical-align: middle; }
@media (prefers-reduced-motion: reduce) { .ss-laser, .ss-cursor { animation: none; } }
"""


if __name__ == "__main__":
    demo.launch(css=CSS)
