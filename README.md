# ScamShield CM

Mobile money scams are everywhere in Cameroon: fake "wrong transfer" refunds,
fake promos, fake agents asking for your code. ScamShield CM is a model that
reads a message and tells you if it is a scam, in English, French and Pidgin.

## Status
Collecting and labelling data.

## Plan
1. Dataset of 600+ labelled messages
2. Baseline model (TF-IDF + logistic regression)
3. Comparison with an LLM and a fine-tuned multilingual model
4. Telegram bot anyone can use

## Code

The scam rules and the receipt template check live in `src/scamshield/rules.py`.
Check a message from the terminal:

```bash
PYTHONPATH=src .venv/bin/python -m scamshield "Vous avez gagné 2 000 000 FCFA, contactez le 677 12 34 56"
```

Run the tests (the dataset checks are skipped when `data/` is missing):

```bash
.venv/bin/python -m unittest discover -s tests
```

## Data collection site
A small anonymous web form (English/French) where people can share mobile money
scam and real messages. It runs on Cloudflare's free tier and exports new
submissions into `data/raw/` for labelling. See [collector/README.md](collector/README.md).
