# Labelling Guide

This guide defines how every message in `data/` is labelled, so labels stay consistent from the first message to the last.

## Files

Messages are grouped by label, then by operator or language. All files have the same columns.

| File | What goes in it |
| --- | --- |
| `data/real/mtn.csv` | Real (`legit`) MTN Mobile Money messages in English or French |
| `data/real/orange.csv` | Real (`legit`) Orange Money messages in English or French |
| `data/real/pidgin.csv` | Real (`legit`) messages in Pidgin, from any operator or person |
| `data/scam/mtn.csv` | Scams that pretend to be MTN or MoMo, in English or French |
| `data/scam/orange.csv` | Scams that pretend to be Orange or Orange Money, in English or French |
| `data/scam/pidgin.csv` | Scams in Pidgin, whoever they pretend to be |
| `data/unsure.csv` | Messages labelled `unsure`, kept out of training |

- **Pidgin wins.** A Pidgin message goes in the `pidgin.csv` file even if it is about MTN or Orange. Write the operator in `notes`.
- **No clear operator.** A scam that names no operator (for example a fake relative asking for money) goes in the file of the operator it asks you to pay with. If there is none, use `mtn.csv` and write "no operator" in `notes`.

## Columns

| Column | What goes in it |
| --- | --- |
| `id` | The file's group and a running number, such as `real-mtn-001` or `scam-orange-012`, so ids never clash between files |
| `text` | The message exactly as received, after anonymising (see below) |
| `label` | `scam`, `legit` or `unsure` |
| `category` | One category from the lists below |
| `language` | `en`, `fr`, `pidgin` or `mixed` |
| `source` | `sms`, `whatsapp` or `other` |
| `date_collected` | The date you added it, as YYYY-MM-DD |
| `notes` | Anything useful: sender looked like a personal number, screenshot only, unsure why, etc. |

## What counts as a scam

A message is a **scam** if its goal is to make you send money, reveal a PIN, code or personal details, or call or click something, under false pretences.

If you cannot decide after reading the rules below, label it `unsure` and write why in `notes`. Unsure messages are kept out of training.

## Scam categories

| Category | What it looks like |
| --- | --- |
| `wrong_transfer` | "I sent you money by mistake, please send it back" |
| `fake_promo` | You won a prize, bonus or lottery and must pay a fee or dial a code to claim it |
| `fake_agent_code` | Someone posing as an agent or customer service asks for your PIN, a confirmation code or to dial a code |
| `account_threat` | Your account or SIM will be blocked or suspended unless you act now |
| `fake_relative` | A friend or family member in an emergency, often writing from a "new number" |
| `fake_job_investment` | Easy jobs, doubling money, crypto or investment returns |
| `other_scam` | Any other scam; describe it in `notes` |

## Legit categories

Collecting these matters as much as collecting scams. They teach the model what normal messages look like, especially the ones that resemble scams.

| Category | What it looks like |
| --- | --- |
| `real_transaction` | Real MoMo or Orange Money confirmations: money received, sent, withdrawn, bills paid |
| `real_promo` | Real operator promos and bundle offers |
| `personal_money` | Normal personal messages that mention money ("I don send the 5000", "envoie-moi le reste demain") |
| `other_legit` | Any other normal message |

## Anonymising (do this before saving)

| Replace | With |
| --- | --- |
| Phone numbers | `[PHONE]` |
| People's names | `[NAME]` |
| Transaction IDs and reference numbers | `[TXID]` |
| Account or card numbers | `[ACCOUNT]` |

**Keep** amounts, operator names, short codes like *126# and links. These are signals the model needs.

## Rules for unclear cases

1. **Copy the text exactly.** Keep typos, capitals, emoji and odd spacing. Scammers' writing style is a signal, so never correct it.
2. **Official-looking text from a personal number is a scam.** Operators do not send official messages from personal numbers. Write "personal number" in `notes`.
3. **A promo you cannot verify is `unsure`,** not `legit`.
4. **One message per row.** If a scam came as a conversation, use the first message that contains the scam attempt.
5. **Duplicates:** if the text is identical, keep one. If it is the same template with different amounts or names, keep up to 3.
6. **Never invent messages.** If you ever add made-up examples, set `source` to `synthetic` and never put them in the test set.
7. **Protect the test set.** When you reach 300 messages, move a random 20% of each file into the same path under `data/test/` (for example `data/test/scam/mtn.csv`) and do not look at them while building the model.

## Changes to this guide

If you change a rule, write the date and the change here, and recheck earlier messages that the change affects.

| Date | Change |
| --- | --- |
| 2026-12-13 | First version |
| 2026-12-15 | Split `data/messages.csv` into `data/real/` and `data/scam/` files by operator and Pidgin, plus `data/unsure.csv`. Ids now carry the file's group. The test set mirrors the same files under `data/test/`. |
