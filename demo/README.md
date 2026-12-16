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
short_description: Check mobile money messages for scam red flags (Cameroon)
---

# ScamShield CM

Paste a suspicious SMS or WhatsApp message and ScamShield CM checks it for common
mobile money scam red flags: fake "you received money" messages, fake prizes,
requests to send money back, requests for your PIN or a code, phone numbers to
call and unofficial links. It works with MTN MoMo and Orange Money messages in
English and French, and explains every red flag it finds.

**This is version 1.** It uses hand-written rules built from about 90 real
Cameroonian messages, so it can miss scams it hasn't seen before. A machine
learning model will follow as more messages are collected.

- Messages you check are not stored or logged.
- Not affiliated with MTN or Orange.
- Received a scam message? [Share it anonymously](https://scamshield-collector.duranmengot801.workers.dev)
  to help improve ScamShield.
