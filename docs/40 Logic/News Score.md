---
title: News Score
tags: [logic, news]
source: PDR §4
requirements: [FR-NEWS-03, FR-NEWS-05]
---

# News Score

Weighted average of headline scores.

- Recency: $w_{age} = 0.5^{\,\text{age days} / 3}$ (half-life 3 days)
- Scope multiplier: company = 1, sector = 0.5, market = 0.25
- Headlines older than lookback window ignored.

Headline scores from keyword list or LLM (switchable provider, JSON) → [[LLM Providers]]. Module: [[sentiment.py]]. Weights: short 0.25, long 0.15.
