---
title: macro.py
type: module
status: planned
phase: 4
requirements: [FR-MACRO-01, FR-MACRO-02, FR-MACRO-03, FR-MACRO-04]
tags: [module]
---

# `macro.py`

Get global factor changes (yfinance); apply local config inputs + sector sensitivity. Output: market score, per-sector score.

- Globals: Brent, USD/PKR, S&P 500, gold, DXY (20-day change).
- Local: SBP rate + trend, CPI, IMF status from config. Warn when manual value > 45 days old.
- Download fail → 0 + warning.
- Formula → [[Economic Score]]. Reqs: [[Req - MACRO]].
