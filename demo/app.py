"""ScamShield CM demo: paste a message, get a verdict and the red flags behind it.

Run locally from the repository root:

    .venv/bin/python demo/app.py

On Hugging Face the scamshield package is copied next to this file (see
demo/deploy.sh); in the repository it is found in ../src.

Privacy: messages are checked in memory and never stored or logged.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "scamshield").exists():
    sys.path.insert(0, str(HERE.parent / "src"))

import gradio as gr  # noqa: E402

from scamshield import check  # noqa: E402

COLLECTOR_URL = "https://scamshield-collector.duranmengot801.workers.dev"
MAX_CHARS = 5000

TEXT = {
    "en": {
        "intro": (
            "# ScamShield CM\n"
            "Paste a suspicious SMS or WhatsApp message to check it for common mobile money scam "
            "red flags. Works with MTN MoMo and Orange Money messages in English and French."
        ),
        "label": "Message",
        "placeholder": "Paste the message here",
        "button": "Check",
        "empty": "Paste a message first.",
        "scam": "### ⚠️ Likely scam\nRed flags found:",
        "clean": (
            "### No red flags found\n"
            "That doesn't prove it's safe: this first version only knows a few types of scam."
        ),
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
            "Collez un SMS ou un message WhatsApp suspect pour y chercher les signes d'arnaque "
            "mobile money les plus courants. Fonctionne avec les messages MTN MoMo et Orange Money, "
            "en français et en anglais."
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

# Made-up examples (fake names and numbers), one of each kind.
EXAMPLES = [
    ["Vous avez gagné 2 000 000 FCFA au tirage MoMo ! Contactez le service promotion au 600 00 00 01 "
     "pour retirer votre prime."],
    ["MobileMoney\nYou have received 50000 XAF from JOHN DOE (600000002) on your mobile money account "
     "at 2026-12-10 Message from sender: Your new balance: 61,200 XAF. Financial Transaction Id: 12345678901."],
    ["Abeg I don send 15000 for your number by mistake, sen am back quick"],
    ["Transfert de 1000 FCFA effectue avec succes a JEAN DUPONT (237600000003) le 2026-12-14 14:59:55. "
     "FRAIS 6 FCFA. transaction Id: 12345678901. Nouveau solde est: 4428 FCFA."],
]


def run_check(message: str, language: str) -> str:
    t = TEXT[LANGUAGES[language]]
    if not message or not message.strip():
        return t["empty"]
    verdict = check(message[:MAX_CHARS])
    if not verdict.is_scam:
        return t["clean"]
    use_french = LANGUAGES[language] == "fr"
    reasons = "\n".join(f"- {rule.reason_fr if use_french else rule.reason}" for rule in verdict.reasons)
    return f"{t['scam']}\n\n{reasons}"


def switch_language(language: str):
    t = TEXT[LANGUAGES[language]]
    return (
        t["intro"],
        gr.update(label=t["label"], placeholder=t["placeholder"]),
        gr.update(value=t["button"]),
        "",  # clear the previous result, which is in the other language
        t["tips"],
        t["about"],
    )


en = TEXT["en"]
with gr.Blocks(title="ScamShield CM", analytics_enabled=False) as demo:
    language = gr.Radio(list(LANGUAGES), value="English", label="Language / Langue")
    intro = gr.Markdown(en["intro"])
    message = gr.Textbox(label=en["label"], placeholder=en["placeholder"], lines=6, max_length=MAX_CHARS)
    button = gr.Button(en["button"], variant="primary")
    result = gr.Markdown()
    gr.Examples(examples=EXAMPLES, inputs=message, cache_examples=False)
    tips = gr.Markdown(en["tips"])
    about = gr.Markdown(en["about"])

    button.click(run_check, inputs=[message, language], outputs=result)
    language.change(switch_language, inputs=language, outputs=[intro, message, button, result, tips, about])


if __name__ == "__main__":
    demo.launch()
