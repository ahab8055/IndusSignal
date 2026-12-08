---
title: technical.py
type: module
status: tested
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

## Score rules (decided 2026-12-06)
Each part in [-1, 1]; score = equal-weight mean of parts that have enough history.

| Horizon | Part | Rule |
| --- | --- | --- |
| Short | trend | (sign(close − SMA20) + sign(close − SMA50)) / 2 |
| Short | momentum | tanh(MACD hist / ATR14) |
| Short | RSI zone | < 30 → +1 (oversold), > 70 → −1, else 0 |
| Short | volume | sign(day return) × clip(volume ratio − 1, 0, 1) |
| Long | 200-day | tanh((close / SMA200 − 1) / 10%) |
| Long | cross | sign(SMA50 − SMA200) |
| Long | 6m / 12m momentum | tanh(return / 20%) |

- RSI + ATR use Wilder smoothing seeded with SMA (TradingView method).
- A steady fall reads oversold → RSI +1 cancels trend −1 → neutral, not SELL. Intended.
- Status **tested** (Phase 2, 2026-12-06). No-look-ahead test covers indicators + both scores.

## Changed (2026-12-09)
- `pressure(df, n=20)` (FR-TECH-05): estimated buy vs sell share of volume. Per bar buy share = (close − low) / (high − low), 0.5 for a flat bar, weighted by volume; last 20 bars + latest bar. Estimate only, shown by [[api.py]].
