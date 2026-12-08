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

Shortest way: `make` lists everything, `make start` runs the scheduler and the dashboard
together (Ctrl+C stops both). `make` needs macOS/Linux, or Git Bash/WSL on Windows; on plain
Windows use the `uv run` commands below, which work everywhere.

```bash
make start                   # scheduler + dashboard
make analyze ARGS="--no-news"
make backtest SYMBOL=LUCK
make check                   # ruff + tests
```

```bash
uv run python main.py demo                       # offline, synthetic prices
uv run python main.py backtest LUCK              # technical strategy vs buy-and-hold
uv run python main.py train                      # ML walk-forward + edge gate
uv run python main.py analyze                    # factor scores + top headlines
uv run python main.py analyze --no-news --no-macro
uv run python main.py analyze --llm keywords     # or ollama/qwen3:8b, anthropic/<model>, ...
uv run python main.py schedule                   # keep running: `daily` Mon-Fri 17:30 PKT, any OS
uv run python main.py daily                      # scheduled run: skip if no new bar, backup, Telegram
uv run python main.py evaluate                   # hit rate + return after costs vs KSE-100
uv run python main.py export signals             # table -> CSV
uv run streamlit run dashboard.py                # dashboard, http://127.0.0.1:8501
```

News model precedence: `--llm` > `user_settings.yaml` (written by the dashboard) >
`news_llm` in `config.yaml`. Paid providers share a $5/month cap; Ollama costs $0.

## Daily run (any OS)

```bash
uv run python main.py schedule            # stays running; starts `daily` Mon–Fri 17:30 Pakistan time
uv run python main.py schedule --at 18:00 # other time (HH:MM, Pakistan time)
```

Keep the terminal open (or start it at login). Started late or woken from sleep after the run
time, it runs straight away; a day with no new price bar is skipped. Ctrl+C stops it.

Output: `reports/`, `logs/run_YYYY-MM-DD.log` (90 days kept),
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
