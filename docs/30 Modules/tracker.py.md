---
title: tracker.py
type: module
status: tested
phase: 5
requirements: [FR-EVAL-03, FR-EVAL-04]
tags: [module]
---

# `tracker.py`

Log every signal; record actual return after 5 and 20 trading days. Output: `signals` table, hit-rate stats.
`hit_curve(con)` (2026-12-09): cumulative hit rate by date for the web app, moved from the old dashboard.

- Writes [[Storage Schema|signals table]] — the only record of real bot quality.
- `evaluate` command reads it (AC-8, after 60 trading days). Your real trades live in `user_trades` (dashboard form).
- Reqs: [[Req - EVAL]].

## Built (Phase 5, 2026-12-06)
- `log` upserts on (date, symbol, horizon): same-day rerun replaces. `fill_returns` uses adjusted closes, 5 / 20 trading days. `stats`: short → ret_5d, long → ret_20d; hit = BUY up / SELL down.
- `shares` not stored (no column); rebuildable from price/stop/config.
- Phase 6: `evaluate` — per horizon × BUY/SELL: hit rate, avg return, after round-trip costs (Rs 200k trade), KSE-100 over same bars, excess. SELL return = −ret (drop avoided).
