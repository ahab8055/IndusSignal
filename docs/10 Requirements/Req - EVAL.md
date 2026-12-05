---
title: Req - EVAL
tags: [requirements, evaluation]
source: SRS §3.8
modules: ["[[backtest.py]]", "[[tracker.py]]"]
---

# Backtesting and tracking (EVAL)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-EVAL-01 | Backtest short-term technical strategy on history incl. commission + fees | M |
| FR-EVAL-02 | Report total return, CAGR, max drawdown, win rate, # trades, next to buy-and-hold | M |
| FR-EVAL-03 | Append every issued signal to log file (CSV or SQLite) — **SQLite chosen** | M |
| FR-EVAL-04 | After 5 and 20 trading days, record actual return per logged signal; report hit rate per horizon | M |
| FR-EVAL-05 | Paper trades from signals, track value | C |

FR-EVAL-01/02 → [[backtest.py]]. FR-EVAL-03/04 → [[tracker.py]] writing [[Storage Schema|signals table]].
