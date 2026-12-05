---
title: ML Score
tags: [logic, ml]
source: PDR §4
requirements: [FR-ML-01, FR-ML-03, FR-ML-04]
---

# ML Score

$$s = 2 \times (p - 0.5)$$

$p$ = model probability that 5-day return beats costs.

> [!warning] Edge gate
> Used **only** when walk-forward accuracy beats majority-class baseline by ≥ 2 percentage points. Otherwise factor unavailable (weight 0) and report says so.

Short horizon only (weight 0.25). Module: [[ml_model.py]].
