---
title: prices.py
type: module
status: tested
phase: 1
requirements: [FR-DATA-01, FR-DATA-02, FR-DATA-03, FR-DATA-04, FR-DATA-05, FR-DATA-06]
tags: [module]
---

# `prices.py`

Get OHLCV from local CSV, psxdata or synthetic data; clean it. Output: date-indexed DataFrame.

- Status: **tested** (Phase 1, 2026-12-06).
- Priority: `data/csv/SYMBOL.csv` → `prices` table (same-day cache) → psxdata. Demo mode → synthetic.
- Stores **raw** prices; returns prices adjusted on read → [[Corporate Actions]]. Warns on `ex_flag` / unexplained gap > 15%.
- KSE-100 (FR-DATA-06): test `psxdata.stocks("KSE100")` in Phase 1; fallback one-off CSV + daily close from `indices()`.
- No new bar since last run → pipeline skips (holiday handling).
- Clean: drop anomaly-flagged rows, dedupe dates, sort.
- psxdata break → clear error (NFR-03); CSV fallback → [[Risks and Mitigations]].
- Reqs: [[Req - DATA]]. Feeds [[technical.py]], [[backtest.py]], [[tracker.py]].

- Corporate-action code lives in `prices.py` (`adjust`, `gap_warnings`) — small, no separate `corporate.py`.
- `demo` + `export` only so far; `main.py` 90-day log pruning deferred to Phase 6.
- Phase 6: incremental fetch — with full history in DB, only bars from last stored date − 10 days are downloaded (raw bars don't change). 20-stock run 5:13 cold → 4:00 warm (NFR-01 < 5 min).
