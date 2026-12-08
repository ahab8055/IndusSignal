# IndusSignal — PSX analysis bot

Daily BUY / HOLD / SELL **signals** for Pakistan Stock Exchange stocks. Signals only: it never
places orders. Specs: `SRS.md`, `PRD.md`; project notes in the Obsidian vault `docs/`.

## Quick start

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/) (it downloads
Python 3.11 itself) and [Node.js 22](https://nodejs.org) for the web app. Works on macOS, Linux
and Windows.

```bash
git clone https://github.com/ahab8055/IndusSignal.git && cd IndusSignal
make setup        # install dependencies + build the web app
make demo         # offline test run, writes a report into reports/
make start        # scheduler + web app at http://127.0.0.1:8000
```

On Windows without `make` (use Git Bash/WSL to get it): `uv sync`, then `npm ci` and
`npm run build` inside `web/`, then run the two parts in two terminals:
`uv run python main.py schedule` and `uv run uvicorn api:app --host 127.0.0.1 --port 8000`.

Leave `make start` running: it does the daily run Mon–Fri 17:30 Pakistan time. Nothing runs
while it is closed. For signals right now, press **Analyze** in the web app or use `make analyze`.

### The web app

- **Stock**: search any PSX symbol and press Analyze to get its signal, chart, estimated
  buy vs sell pressure, and a plan: when to sell, when to buy again. Add it to your watchlist there.
- **Today**, **Backtest**, **Paper tracking**, **Settings** (watchlist, news model).
- It has no login, so it only listens on this computer (`127.0.0.1`). Do not expose it to a network.
- Buy/sell pressure is an estimate from daily price and volume, not a count of real traders.
  The plan gives price levels and conditions, not dates.

### Make it yours (`config.yaml`)

- `watchlist` — the PSX symbols you follow; also editable in the web app. Add each one under `companies:` with its sector and news keywords to get company news.
- `risk.account_pkr` — your account size; share counts are sized from it.
- `costs` — your broker's fees. The defaults are one broker's schedule and two items are still
  marked `TODO: confirm`; check them against a real contract note.
- `corporate_actions` — bonus issues / splits of your stocks (PSX history is not adjusted).

### Optional

- **News model.** Default is the free local `ollama/qwen3:8b` (`ollama pull qwen3:8b`, needs
  https://ollama.com). Without Ollama the first news batch waits about a minute, then falls
  back to keyword scoring; pick `keywords` on the web app's Settings page to skip the wait.
- **Paid news models / Telegram.** `cp .env.example .env` and fill in the keys you use.
  Never commit `.env`.

### Read this before trusting it

Signals only: the bot never places orders and is not financial advice. Its accuracy is unproven
until the Paper tracking page shows 60 trading days of logged signals; treat BUY/SELL as ideas
to check, not instructions.

## Commands

Shortest way: `make` lists everything, `make start` runs the scheduler and the web app
together (Ctrl+C stops both). `make` needs macOS/Linux, or Git Bash/WSL on Windows; on plain
Windows use the `uv run` commands below, which work everywhere.

```bash
make start                   # scheduler + web app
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
uv run uvicorn api:app --host 127.0.0.1 --port 8000   # web app (after `make web`)
```

News model precedence: `--llm` > `user_settings.yaml` (written by the web app) >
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

## Contributing

Issues and pull requests are welcome.

- `make check` (ruff + tests) must pass; CI runs the same on every pull request.
- Every module has tests; name the requirement ID from `SRS.md` (e.g. FR-ML-03) in tests and commits.
- Hard rules: Python 3.11, never add order placement, never commit `.env` or real trade data.
- Project notes and decisions live in `docs/` (an Obsidian vault; plain Markdown, readable anywhere).

## License

[MIT](LICENSE). Provided as is, with no warranty; you alone are responsible for any trading
decision you make with it.
