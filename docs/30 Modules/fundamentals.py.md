---
title: fundamentals.py
type: module
status: tested
phase: 5
requirements: [FR-FUND-01, FR-FUND-02, FR-FUND-03]
tags: [module]
---

# `fundamentals.py`

Read screener values or config overrides; score valuation. Output: score or None.

- Inputs: P/E, dividend yield, ROE. Config overrides win.
- None → factor excluded, weight redistributed.
- Long horizon only (weight 0.35) → [[Fundamentals Score]].
- Reqs: [[Req - FUND]].

## Built (Phase 5, 2026-12-06)
- `psxdata.screener()` (760 stocks: sector code, pe_ratio, dividend_yield). **No ROE** in screener → P/E + yield only (user decision).
- Sector median per screener sector code, ≥ 3 peers, positive P/E only. Overrides in `fundamentals_overrides` win. Daily `fundamentals_snapshots`.
- Screener down → every stock `None` → factor left out.
