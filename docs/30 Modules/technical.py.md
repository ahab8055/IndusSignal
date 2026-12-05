---
title: technical.py
type: module
status: planned
phase: 2
requirements: [FR-TECH-01, FR-TECH-02, FR-TECH-03, FR-TECH-04]
tags: [module]
---

# `technical.py`

Calculate indicators; produce short-term + long-term scores with plain-language reasons.

- Indicators: SMA 20/50/200, EMA 12/26, MACD, RSI 14, Bollinger, ATR 14, volume ratio, 52w high/low distance. Hand-written pandas.
- Short score: trend, momentum, overbought/oversold, volume. Long score: 200d avg, golden/death cross, 6m + 12m momentum.
- ATR14 also feeds stops → [[Risk and Position Sizing]].
- Exit check: spot-check RSI + SMA vs TradingView / broker chart.
- Reqs: [[Req - TECH]].
