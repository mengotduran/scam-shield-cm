---
title: ScamShield CM
emoji: 🛡️
colorFrom: yellow
colorTo: blue
sdk: gradio
sdk_version: 6.33.1
python_version: "3.10"
app_file: app.py
pinned: false
short_description: Real or fake? Spot mobile money scams (Cameroon)
---

# ScamShield CM

**Real or fake?** Play the challenge: read a mix of real and fake MTN MoMo and
Orange Money messages, guess which are scams, and see if you beat ScamShield.
The challenge messages are made up (invented names and numbers) but copy real
formats and real scam tricks.
Some cards are PIN pop-ups: the scam where someone says "I sent you money",
then a real withdrawal request asks for your PIN. Receiving money never needs
your PIN.

**Check a message.** Paste a suspicious SMS or WhatsApp message and ScamShield CM
checks it for common mobile money scam red flags: fake "you received money" messages, fake prizes,
requests to send money back, requests for your PIN or a code, phone numbers to
call and unofficial links. It works with MTN MoMo and Orange Money messages in
English and French, explains every red flag it finds and highlights it in the message.
Besides "likely scam" and "no red flags", it can answer "this takes money from
you" (a PIN prompt) and "unknown format" (says money arrived, in a format it
doesn't know, so check your balance yourself).

**This is version 1.** It uses hand-written rules built from about 90 real
Cameroonian messages, so it can miss scams it hasn't seen before. A machine
learning model will follow as more messages are collected.

- Messages you check are not stored or logged.
- Not affiliated with MTN or Orange.
- Received a scam message? [Share it anonymously](https://scamshield-collector.duranmengot801.workers.dev)
  to help improve ScamShield.
