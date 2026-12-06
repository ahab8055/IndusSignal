---
title: dashboard.py
type: module
status: written
phase: 4
requirements: [FR-UI-06]
tags: [module]
---

# `dashboard.py`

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
