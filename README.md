# IndusSignal — PSX analysis bot

Daily BUY / HOLD / SELL **signals** for Pakistan Stock Exchange stocks. Signals only: it never
places orders. Specs: `SRS.md`, `PRD.md`; project notes in the Obsidian vault `docs/`.

## Setup

```bash
uv sync                      # Python 3.11
cp .env.example .env         # optional: API keys for paid news models (never commit .env)
ollama pull qwen3:8b         # free local news model (default); needs https://ollama.com
```

## Commands

```bash
uv run python main.py demo                       # offline, synthetic prices
uv run python main.py backtest LUCK              # technical strategy vs buy-and-hold
uv run python main.py train                      # ML walk-forward + edge gate
uv run python main.py analyze                    # factor scores + top headlines
uv run python main.py analyze --no-news --no-macro
uv run python main.py analyze --llm keywords     # or ollama/qwen3:8b, anthropic/<model>, ...
uv run python main.py daily                      # scheduled run: skip if no new bar, backup, Telegram
uv run python main.py evaluate                   # hit rate + return after costs vs KSE-100
uv run python main.py export signals             # table -> CSV
uv run streamlit run dashboard.py                # Settings page, http://127.0.0.1:8501
```

News model precedence: `--llm` > `user_settings.yaml` (written by the dashboard) >
`news_llm` in `config.yaml`. Paid providers share a $5/month cap; Ollama costs $0.

## Daily run (macOS launchd)

Mon–Fri 17:30 local time (PKT), after PSX close. If the Mac is asleep, it runs on wake.
A day with no new price bar (weekend, holiday) is logged as skipped.

```bash
cp deploy/com.indussignal.daily.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.indussignal.daily.plist   # install
launchctl kickstart gui/$(id -u)/com.indussignal.daily                               # run now
launchctl bootout gui/$(id -u)/com.indussignal.daily                                 # uninstall
```

Output: `reports/`, `logs/run_YYYY-MM-DD.log` (90 days kept), `logs/launchd.*.log`,
DB backup in `backups/` (30 kept).

## Telegram alerts (optional)

1. In Telegram, message `@BotFather`, send `/newbot`, copy the token.
2. Send any message to your new bot.
3. Open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
4. Put both in `.env`: `TELEGRAM_BOT_TOKEN=...`, `TELEGRAM_CHAT_ID=...`

`daily` then sends a summary after each run and an alert if a run fails.
Without them, alerts are skipped with a log warning.

## Tests

```bash
uv run pytest && uv run ruff check .
```
