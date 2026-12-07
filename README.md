# ARX Reply Keyboard Digital Service Bot

A Telegram bot for legitimate social campaign planning and creative services. It does not sell artificial likes, views, followers, or reactions.

## Render
- Build: `pip install -r requirements.txt`
- Start: `python bot.py`
- Environment variables:
  - `BOT_TOKEN`: BotFather token
  - `ADMIN_IDS`: numeric Telegram user ID(s), comma-separated
  - `PYTHON_VERSION`: `3.11.9`

## Features
- Reply Keyboard main menu
- Service order creation and coin deduction
- Nagad number configurable from Admin Panel
- Admin-configurable coins per BDT
- Payment verification and coin crediting
- Order completion or rejection with refund
- Referral bonus after first approved payment
- Text broadcast and basic statistics

SQLite uses a local file. Render's ephemeral disk can lose data on restart/redeploy; configure persistent storage or a managed database before production. Verify payments against actual Nagad transaction records before approving. Never request passwords or OTPs.
