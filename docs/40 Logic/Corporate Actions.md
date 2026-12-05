---
title: Corporate Actions
tags: [logic, data]
source: user decision 2026-12-05
requirements: [FR-DATA-03]
---

# Corporate Actions (price adjustment)

> [!danger] Why it matters
> psxdata returns prices with **no corporate-action adjustment** (checked in its scraper, 2026-12-05). PSX bonus issues are common. On the ex-date the price drops with no real loss → fake SELL signals, broken indicators, corrupt backtest + ML labels.

- **Source of truth:** `corporate_actions` list in `config.yaml`, entered by user (few per year for 8 stocks).

```yaml
corporate_actions:
  - {symbol: LUCK, ex_date: 2026-10-15, type: bonus, ratio: 0.10}   # 10% bonus shares
  - {symbol: ENGRO, ex_date: 2026-09-01, type: dividend, amount: 12.5}
```

- **Adjust on read:** raw `prices` never overwritten ([[Storage Schema]]). Factor applied to all bars **before** ex_date:
  - bonus ratio $b$: price × $\frac{1}{1+b}$, volume × $(1+b)$
  - split $n$-for-1: price × $\frac{1}{n}$
  - right / cash dividend: factor $= \frac{P_{prev} - D}{P_{prev}}$ ($D$ = dividend, or theoretical rights value)
- **Warn** (not fail) when psxdata `ex_flag` (XD / XB / XR) seen or overnight gap > 15% with no matching entry.
- Unknown: whether PSX's own historical table is already adjusted — **test in Phase 1** before applying factors (double adjustment = same bug in reverse).

Module: [[prices.py]]. Must be unit-tested with a worked bonus example.
