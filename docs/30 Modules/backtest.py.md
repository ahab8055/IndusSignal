---
title: backtest.py
type: module
status: tested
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

## Rules (Phase 2, 2026-12-06)
- Entry: short score > buy threshold at D's close (needs SMA50) → buy D+1 open, whole cash, integer shares.
- Exit: score < sell threshold → D+1 open; stop = entry − 2×ATR14, target = entry + 2R; stop checked first when both hit; gap through stop fills at open.
- Costs: `psxbot/costs.py`, each side; warns while `costs.unconfirmed` non-empty.
- Status **tested**. First live run (2024-11 → 2026-12): strategy far behind buy-and-hold on LUCK / ENGROH / MEBL in a strong bull market (e.g. MEBL −0.2% vs +134%). Technical score alone not an edge; **no tuning** to avoid overfitting.
