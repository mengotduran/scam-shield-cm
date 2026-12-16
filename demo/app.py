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

import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "scamshield").exists():
    sys.path.insert(0, str(HERE.parent / "src"))

import gradio as gr  # noqa: E402

from challenge import CARDS  # noqa: E402
from scamshield import check, highlight  # noqa: E402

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
COLORS = {tag: "red" for tags in RULE_TAGS.values() for tag in tags}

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


def tagged(text: str, lang: str) -> list[tuple[str, str | None]]:
    """The message split into pieces, red flags tagged in the chosen language."""
    index = 0 if lang == "en" else 1
    return [(piece, RULE_TAGS[name][index] if name else None) for piece, name in highlight(text)]


def reasons_list(verdict, lang: str) -> str:
    return "\n".join(f"- {rule.reason_fr if lang == 'fr' else rule.reason}" for rule in verdict.reasons)


# --- Check a message ---------------------------------------------------------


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
    return result, gr.update(value=tagged(message, lang), label=t["highlight_label"], visible=True)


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
        gr.update(value=tagged(card.text, lang), visible=True),
        gr.update(value=t["next"], visible=True),
        score,
    )


def make_guess(says_fake: bool, state: dict, language: str):
    if state["guess"] is None and state["pos"] < len(state["order"]):
        card = CARDS[state["order"][state["pos"]]]
        state = {**state, "guess": says_fake}
        state["you"] += says_fake == card.is_scam
        state["model"] += check(card.text).is_scam == card.is_scam
    return (state, *render_game(state, language))


def guess_real(state: dict, language: str):
    return make_guess(False, state, language)


def guess_fake(state: dict, language: str):
    return make_guess(True, state, language)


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
        card_marked = gr.HighlightedText(
            show_label=False, color_map=COLORS, combine_adjacent=False, visible=False
        )
        reveal = gr.Markdown(visible=False)
        next_button = gr.Button(en["next"], variant="primary", visible=False)
        score = gr.Markdown()

    with gr.Tab(en["tab_check"]) as check_tab:
        check_intro = gr.Markdown(en["check_intro"])
        message = gr.Textbox(label=en["label"], placeholder=en["placeholder"], lines=6, max_length=MAX_CHARS)
        button = gr.Button(en["button"], variant="primary")
        result = gr.Markdown()
        marked = gr.HighlightedText(
            label=en["highlight_label"], color_map=COLORS, combine_adjacent=False, visible=False
        )
        gr.Examples(examples=EXAMPLES, inputs=message, cache_examples=False)

    tips = gr.Markdown(en["tips"])
    about = gr.Markdown(en["about"])

    game_view = [progress, card_text, real_button, fake_button, reveal, card_marked, next_button, score]
    demo.load(start, inputs=language, outputs=[state, *game_view])
    real_button.click(guess_real, inputs=[state, language], outputs=[state, *game_view])
    fake_button.click(guess_fake, inputs=[state, language], outputs=[state, *game_view])
    next_button.click(next_card, inputs=[state, language], outputs=[state, *game_view])

    button.click(run_check, inputs=[message, language], outputs=[result, marked])
    language.change(
        switch_language,
        inputs=[language, state],
        outputs=[intro, game_tab, game_intro, *game_view, check_tab, check_intro, message, button,
                 result, marked, tips, about],
    )


if __name__ == "__main__":
    demo.launch()
