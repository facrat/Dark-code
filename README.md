# DARK CODE — Telegram shop bot

A minimal Telegram bot for selling the DARK CODE PDF through Telegram Stars.

## Included
- Russian-language welcome screen and menu
- Book overview and benefits
- Telegram Stars invoice for **1000 XTR**
- PDF delivery after Telegram confirms successful payment
- Support contact configurable through environment variable

## Important Telegram payment note
DARK CODE is a digital product delivered inside Telegram. Telegram requires digital goods sold in bots to use Telegram Stars (currency `XTR`). The bot therefore uses Stars checkout, not a simultaneous RUB/YooKassa checkout inside Telegram.

## Setup
1. Create a bot with [@BotFather](https://t.me/BotFather).
2. If a token was previously exposed in a chat, revoke it in BotFather and use the replacement token only.
3. Copy `.env.example` to `.env`.
4. Put the new token in `BOT_TOKEN`. Do not send it in chats or commit `.env` to Git.
5. Optionally change `SUPPORT_USERNAME`.
6. Install Python 3.10+ and dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
   pip install -r requirements.txt
   ```
7. Start:
   ```bash
   python app/bot.py
   ```

The PDF is bundled at `app/DARK_CODE.pdf`.

## Before public launch
- Keep the process running on a VPS or another always-on host.
- Test a purchase using Telegram's payment test facilities where available.
- Add a privacy/support contact and a clear refund policy.
- Monitor logs and verify that the PDF is delivered after successful payment.
