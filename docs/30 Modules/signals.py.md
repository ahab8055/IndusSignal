---
title: signals.py
type: module
status: tested
phase: 5
requirements: [FR-SIG-01, FR-SIG-02, FR-SIG-03, FR-SIG-04, FR-SIG-05, FR-SIG-06]
tags: [module]
---

# `signals.py`

Weighted combination → action, confidence, stop, target, size. Output: Signal object per stock + horizon.

- [[Signal Scoring]] → [[Confidence]] → [[Risk and Position Sizing]].
- PDR worked example (Rs 1,000,000 → 666 shares) **must be a test case**.
- User overrides from config with note (FR-SIG-06).
- Reqs: [[Req - SIG]].

## Built (Phase 5, 2026-12-06)
- `combine`, `action` (strict ±0.25), `confidence`, `size`, `build` → `Signal` dataclass.
- Worked example test: 300 / ATR 6 → stop 288, target 324, **666 shares** ✅. Random test: never > 20% cap or > 1% risk.
- Override (`signal_overrides`, per stock, optional horizon, note required) replaces action. BUY without valid ATR → HOLD with note.
- Entry = last adjusted close; report says real fill = next open.

## Changed (2026-12-09)
- `plan(sig, levels, thresholds, trades, weights)` (FR-SIG-07): sell-when / buy-when lines from stored stop, target, score vs thresholds, SMA levels, weakest used factors; typical holding days + exit reasons from backtest trades (short horizon only). No date forecast.
