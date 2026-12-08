---
title: File Layout
tags: [architecture, storage]
source: PDR §5
---

# File Layout and Storage

All local. No DB server, no cloud. Structured data in **one SQLite file `data/psxbot.db`**; its `signals` table is the only record of how good the bot really is → [[Storage Schema]].

```
psx_bot/
├── CLAUDE.md              # project rules for Claude Code
├── config.yaml            # watchlist, weights, risk, costs, LLM providers, manual economic inputs
├── user_settings.yaml     # model choice + watchlist from web app (gitignored)
├── .env                   # LLM API keys (never committed)
├── main.py                # command-line entry point
├── api.py                 # FastAPI: JSON API + serves web/dist (make dashboard)
├── web/                   # React app (Vite); make web builds web/dist
├── psxbot/                # one file per module (see Module Map)
├── tests/                 # pytest unit tests
├── data/
│   ├── csv/               # optional manual price files, SYMBOL.csv
│   ├── psxbot.db          # SQLite (WAL): prices, headlines, signals, ... 
│   └── cache/             # raw HTTP cache only, if needed
├── models/                # trained model files, e.g. ml_2026-12-04.joblib
├── logs/
│   └── run_YYYY-MM-DD.log # one per run, kept 90 days
├── backups/               # daily psxbot.db copies, keep 30
├── schema.sql             # DB schema; version in PRAGMA user_version
├── pyproject.toml, uv.lock # uv-managed deps; psxdata pinned
├── .github/workflows/     # ruff + pytest on push
└── reports/               # report_2026-12-04.html / .md
```

Schema → [[Storage Schema]]. Module list → [[Module Map]]. Storage choice → [[Tech Stack Decisions]].
