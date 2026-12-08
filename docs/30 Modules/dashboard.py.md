---
title: dashboard.py
type: module
status: superseded
phase: 7
requirements: [FR-UI-06]
tags: [module]
---

# `dashboard.py`

> [!warning] Superseded 2026-12-09
> Deleted. Replaced by [[api.py]] + [[web]] (React + FastAPI). Kept as history.

Streamlit + Plotly web UI. Run: `streamlit run dashboard.py`. Bound to **127.0.0.1**, no login.

| Page | Shows | Phase |
| --- | --- | --- |
| Settings | LLM provider/model picker, which keys are set, this month's spend vs $5 cap | 4 |
| Today | Signals table: action, confidence, reasons, stop, target, size | 7 |
| Stock | Candlesticks + moving averages + BUY/SELL markers + stop/target lines; recent news | 7 |
| Backtest | Equity curve, win rate, vs buy-and-hold | 7 |
| Paper tracking | Signal accuracy over time vs 3-month gate; record-my-trade form | 7 |

- **Read-only** over pipeline output ([[Storage Schema]], cache, backtest output). Only writes `user_settings.yaml` and the `user_trades` table ("record my trade" form). No "run analysis" button. SQLite WAL makes concurrent read/write safe.
- Never accepts or displays API keys → [[LLM Providers]].
- Reverses PDR "no server" → [[Tech Stack Decisions]]. Reqs: [[Req - UI]].

## Built (Phase 4, 2026-12-06)
- Settings page only (`dashboard.py` at repo root): model picker (keywords + `ollama list` + `cloud_models`), keys set/not set, month spend vs cap; Save → `user_settings.yaml`.
- `.streamlit/config.toml` binds 127.0.0.1 (verified with lsof). AppTest smoke test: page renders, key value never shown, Save writes file.
- Status `written`: other pages come in Phase 7.

## Built (Phase 7, 2026-12-08)
- Five pages via sidebar radio: Today, Stock, Backtest, Paper tracking, Settings. No run button.
- Today: latest signals, BUY/SELL first, with reasons + shares (schema v2).
- Stock: Plotly candlesticks + SMA50/200 + BUY/SELL markers + last BUY stop/target lines; 10 latest headlines. Prices read from DB only (no fetch).
- Backtest: equity vs buy-and-hold recomputed from DB prices; stats table; saved `backtest_runs` history.
- Paper tracking: days logged vs 60-day gate, `evaluate(fill=False)` table, cumulative hit rate, record-my-trade form → `user_trades` (shares/price > 0).
- Tests: every page renders on synthetic and empty DB; visiting all pages leaves every table count unchanged; trade form insert + rejection; settings test kept. Rendered OK on a copy of the real DB.
