---
title: Project Overview
tags: [overview]
source: [SRS §1, PDR §1]
---

# Project Overview

Signals-only tool. Each trading day rates watchlist stocks on the Pakistan Stock Exchange (PSX) **BUY / HOLD / SELL**, separately for:
- **Short term** — ~5–20 trading days
- **Long term** — 3 months+

Never places orders; user trades via own broker. See [[Constraints and Assumptions]].

## Scope v1.0
In:
- Daily price data for configurable watchlist → [[Req - DATA]]
- Technical indicators + ML short-term direction model → [[Req - TECH]], [[Req - ML]]
- News collection + sentiment per company and market → [[Req - NEWS]]
- Global + Pakistani economic factors (oil, USD/PKR, global markets, SBP policy rate, inflation) → [[Req - MACRO]]
- Basic fundamentals (P/E, dividend yield, ROE) for long term → [[Req - FUND]]
- Combined signals w/ confidence, stop, target, size → [[Req - SIG]]
- Backtest, signal log, daily reports → [[Req - EVAL]], [[Req - UI]]

> [!failure] Out of scope v1.0
> Broker order placement · intraday/tick trading · derivatives · mobile app · multi-user.

## Design goals (priority order)
1. **Honest output** — never show unearned accuracy; switch off factors that add no value. → [[ML Score]], [[Req - NFR]] NFR-04
2. **Explainable signals** — every score has plain-language reasons. → FR-TECH-04
3. **Hard to break** — one source failing ≠ run failing; gap marked. → NFR-02, FR-MACRO-04
4. **Tunable without code** — weights, thresholds, risk in `config.yaml`. → NFR-09
5. **Cheap to run** — free data; Claude only for news scoring. → NFR-11

## Shape
Modular Python pipeline, run once/day after close. See [[Architecture]] and [[Module Map]].
