---
title: Req - TECH
tags: [requirements, technical]
source: SRS §3.2
modules: ["[[technical.py]]"]
---

# Technical analysis (TECH)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-TECH-01 | Calculate SMA 20/50/200, EMA 12/26, MACD, RSI 14, Bollinger Bands, ATR 14, volume ratio, 52-week high/low distance | M |
| FR-TECH-02 | Short-term technical score −1…+1 from trend, momentum, overbought/oversold, volume | M |
| FR-TECH-03 | Long-term trend score from 200-day avg, golden/death crosses, 6- and 12-month momentum | M |
| FR-TECH-04 | Plain-language reason for every part of each score | M |
| FR-TECH-05 | Estimated buy vs sell share of volume from daily bars (close position in the day's range × volume, last 20 bars + latest bar). Estimate, not trader counts (added 2026-12-09) | S |

Implemented by [[technical.py]]. Indicators hand-written in pandas, no TA-Lib → [[Tech Stack Decisions]].
