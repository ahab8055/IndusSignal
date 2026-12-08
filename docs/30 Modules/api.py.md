---
title: api.py
type: module
status: tested
phase: 9
requirements: [FR-UI-06, FR-UI-07, FR-TECH-05, FR-SIG-07]
tags: [module]
---

# `api.py`

FastAPI JSON API over the `psxbot` modules; also serves the built [[web]] app (`web/dist`). Run: `make dashboard` (`uvicorn api:app --host 127.0.0.1 --port 8000`). Replaced [[dashboard.py]] 2026-12-09.

| Endpoint | Does | Reuses |
| --- | --- | --- |
| `GET /api/symbols` | All PSX symbols (screener, cached) + watchlist | [[fundamentals.py]] |
| `PUT /api/watchlist` | Save watchlist → `user_settings.yaml` | [[config.py]] `save_user_settings` |
| `GET /api/signals/today` | Latest signals, BUY/SELL first | `signals` table |
| `GET /api/stocks/{sym}` | Candles + SMAs, markers, latest signal, headlines, pressure, plan | [[prices.py]], [[technical.py]], [[signals.py]], [[backtest.py]] |
| `POST /api/analyze` | Live pipeline now for ≤ 10 symbols (none = watchlist); one run at a time (409) | [[main.py]] `_live(allow_train=False)` |
| `GET /api/backtest/{sym}` | Equity vs buy-and-hold, stats, saved runs | [[backtest.py]] |
| `GET /api/tracking` | Days vs 60-day gate, evaluation, hit curve | [[tracker.py]] |
| `GET/POST /api/trades` | Record-my-trade → `user_trades` | — |
| `GET /api/settings`, `PUT /api/settings/news-llm` | Model picker, key set/not set, spend | [[llm.py]] |

- **Writes:** `user_settings.yaml`, `user_trades`, and what `analyze` writes (prices, signals, report). GETs write nothing (tested).
- **Local only, no login.** Guards: Host header must be `127.0.0.1`/`localhost`, no CORS, JSON-only writes, symbols match `^[A-Z0-9]{1,12}$` and exist in the screener list. Never returns API key values → [[LLM Providers]].
- One SQLite connection per request, opened inside the endpoint (sync endpoints run in a thread pool; sqlite3 connections are per thread).
- On-demand runs never train the ML model; see [[Decisions and Open Questions]].

## Built (2026-12-09)
- `tests/test_api.py`: every GET 200 on filled + empty DB and no table changes; today order; stock chart/pressure/plan; backtest + tracking shapes; trade insert + rejections; watchlist save; analyze (mocked pipeline) incl. 409 busy, 422 unknown symbol, 502 no data; settings hide keys; foreign Host 400, non-JSON write 422, no CORS header.
- Live check on a copy of the real DB: all endpoints 200; on-demand FFC run 49 s; listens on 127.0.0.1 only.
