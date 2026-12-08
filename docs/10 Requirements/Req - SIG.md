---
title: Req - SIG
tags: [requirements, signals]
source: SRS §3.7
modules: ["[[signals.py]]"]
---

# Signals and risk (SIG)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-SIG-01 | Combine factor scores with config weights → one short-term + one long-term score per stock | M |
| FR-SIG-02 | BUY above buy threshold, SELL below sell threshold, HOLD between | M |
| FR-SIG-03 | Confidence High/Medium/Low from score size + factor agreement | M |
| FR-SIG-04 | BUY: entry price, ATR stop-loss, target, share qty sized to risk per trade | M |
| FR-SIG-05 | Never size position above max account share set in config | M |
| FR-SIG-06 | User override of a stock's signal in config, with note why | S |
| FR-SIG-07 | Exit + re-entry plan per signal: target, stop, score conditions, typical holding days from backtest; no date forecast (added 2026-12-09) | S |

Implemented by [[signals.py]]. Logic: [[Signal Scoring]], [[Confidence]], [[Risk and Position Sizing]].
