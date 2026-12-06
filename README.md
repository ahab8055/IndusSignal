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
uv run python main.py export signals             # table -> CSV
uv run streamlit run dashboard.py                # Settings page, http://127.0.0.1:8501
```

News model precedence: `--llm` > `user_settings.yaml` (written by the dashboard) >
`news_llm` in `config.yaml`. Paid providers share a $5/month cap; Ollama costs $0.

## Tests

```bash
uv run pytest && uv run ruff check .
```
