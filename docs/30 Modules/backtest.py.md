---
title: backtest.py
type: module
status: planned
phase: 2
requirements: [FR-EVAL-01, FR-EVAL-02]
tags: [module]
---

# `backtest.py`

Simulate short-term technical strategy on history with costs. Output: performance stats.

- Stats: total return, CAGR, max drawdown, win rate, # trades, vs buy-and-hold.
- Costs per side from config → [[Trading Costs]] (Finqalab standard 0.25%, not welcome rate). Warn while any item is `TODO: confirm`.
- Returns shown **pre-tax** (CGT excluded).
- Uses adjusted prices ([[Corporate Actions]]). Hand-written, no backtest library. Results → `backtest_runs` table.
- Reqs: [[Req - EVAL]].
