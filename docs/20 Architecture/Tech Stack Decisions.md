---
title: Tech Stack Decisions
tags: [architecture, decisions]
source: PDR §6
---

# Tech Stack Decisions

| Decision | Choice | Alternative | Why |
| --- | --- | --- | --- |
| Language | Python 3.11+ | Node.js | Best data/ML libs; psxdata needs 3.11 |
| PSX data | psxdata | pypsx, paid vendor API | Free, maintained, handles PSX site changes; paid vendor = fallback |
| Indicators | Hand-written pandas | TA-Lib | No compiled dep; each formula readable + testable |
| ML model | scikit-learn HistGradientBoosting | LSTM / deep learning | Small tabular data, fast, less overfit; DL needs far more data than PSX offers |
| News scoring | Keywords + switchable LLM (Claude, Gemini, OpenAI, Grok, Ollama Qwen) via `openai` client | FinBERT; LiteLLM; 5 native SDKs | One dep, one code path; local Qwen free default; cloud LLMs know Pakistani context. Changed 2026-12-05 |
| Storage | **SQLite** (WAL, stdlib `sqlite3`) + joblib models | CSV, DuckDB, PostgreSQL | No server; concurrent pipeline write + dashboard read; DuckDB locks other processes; Postgres overkill for ~1 GB. Changed 2026-12-05 → [[Storage Schema]] |
| Scheduling | `main.py schedule` (stdlib loop, any OS; replaced macOS `launchd` 2026-12-08) | cron, always-on service | Runs missed job after sleep. No new bar → skip (no holiday calendar; PSX holidays lunar). Changed 2026-12-05 |
| Packaging | `uv` + `pyproject.toml` + lockfile; psxdata pinned | pip + requirements.txt, poetry | Fast, reproducible; alpha dep can't drift |
| Lint / test / CI | ruff + pytest; GitHub Actions on private repo | flake8+black+isort, mypy | One tool; tests run every push; mypy skipped for now |
| Dataframes | pandas | polars | sklearn, Streamlit, Plotly take pandas; size tiny |
| Backtester | Hand-written | vectorbt, backtesting.py | Finqalab per-share + CDC min fees and stop rules fit badly; ~150 lines |
| ML tracking | JSON metrics beside `.joblib` | MLflow | One user, one model |
| LLM output check | pydantic (ships with `openai`) | hand checks | No new dep |
| Alerts | Telegram Bot API (one HTTP call) | email | Failure alert + daily summary |
| Logs | stdlib `logging`, file per run, 90 days | — | Unattended runs need a trail |
| Reports | Static HTML + Markdown | — | Files, no server |
| Web UI | React + TypeScript (Vite, Tailwind, lightweight-charts) over a FastAPI JSON API, 127.0.0.1 only | Streamlit + Plotly (used 2026-12-05 → 12-09), Next.js | User wanted a proper interactive app: stock search, on-demand analysis. One process serves API + built app. Adds Node 22 to setup. Changed 2026-12-09 |

> [!note] Upgrade triggers
> - psxdata unreliable → licensed vendor (e.g. Capital Stake). See [[External Data Sources]].
