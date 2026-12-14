# Development Task Bot for Telegram

[简体中文](README.zh-CN.md)

Turn a bug or feature into an ordered development checklist. The bot tracks dependencies and shows what can start next; it does not change code or deploy anything itself.

## Example

In a fresh private chat, send these commands one at a time:

```text
/dev bug Login screen freezes
/ready
/done 1
/ready
```

A bug workflow starts with reproduction, followed by fixing, regression testing, and release verification. A feature workflow starts with acceptance criteria. Use the actual task IDs the bot returns.

| Command | Action |
| --- | --- |
| `/dev bug <title>` / `/dev feature <title>` | Create four linked development tasks |
| `/task <title>` | Add one task |
| `/depends 2 1` / `/unlink 2 1` | Add or remove the dependency of #2 on #1 |
| `/tasks [page]` / `/ready [page]` | List open or unblocked tasks |
| `/done 1` | Complete task #1 |
| `/lang en` / `/lang zh` | English (default) or Simplified Chinese |
| `/start`, `/help`, `/ping` | Get started, show help, and check availability |

## Run locally

Requires **Python 3.10+** and no third-party packages. Create a bot with [@BotFather](https://t.me/BotFather) using `/newbot`, then open a terminal in the project directory. Never commit your token.

**Linux / macOS (Bash):**

```bash
read -rsp 'Bot token: ' TELEGRAM_BOT_TOKEN; echo
export TELEGRAM_BOT_TOKEN
python3 bot.py
```

**Windows (PowerShell 7):**

```powershell
$env:TELEGRAM_BOT_TOKEN = Read-Host "Bot token" -MaskInput
python bot.py
```

Send `/start` in a private chat. Run one instance per token. This project uses [long polling](https://core.telegram.org/bots/api#getupdates), not webhooks. Press Ctrl+C to stop.

Tasks and language preferences are stored in SQLite (`tasks.sqlite3` unless `TASK_BOT_DB` is set). Each user has a separate list of up to 500 tasks. Switching languages does not change saved titles. Do not send secrets in tasks or commit the database.

Run local tests with `python -m unittest -v`. No token is required.

## Prototype: Change Impact Lab

[Open the prototype file](prototypes/change-impact.html). Download it and open it in a browser to switch between three fictional changes and preview their affected components, risk, and proposed checks. It is an offline mockup: no real repository scanning, network access, or Telegram integration.

## Mobile prototype

[Open the mobile starter](mobile/README.md) for a bilingual task board with demo dependencies. It runs separately from the Telegram bot.
