---
title: Confidence
tags: [logic, signals]
source: PDR §4
requirements: [FR-SIG-03]
---

# Confidence

- agreement = share of available factors whose sign matches $S$
- $c = |S| \times \text{agreement}$

| Level | Rule |
| --- | --- |
| High | $c \ge 0.35$ |
| Medium | $c \ge 0.15$ |
| Low | $c < 0.15$ |

Used by [[signals.py]]. Input: [[Signal Scoring]].
