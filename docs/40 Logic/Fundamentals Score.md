---
title: Fundamentals Score
tags: [logic, fundamentals]
source: SRS §3.6
requirements: [FR-FUND-01, FR-FUND-02, FR-FUND-03]
---

# Fundamentals Score

Valuation score −1…+1 from P/E, dividend yield, ROE. Config overrides > screener values. None available → factor left out, weight shared among others ([[Signal Scoring]]).

## Mapping (decided 2026-12-05)
Not in SRS/PDR. Each metric vs **sector median**, squashed with tanh, then averaged over available metrics:

$$
s_{PE} = \tanh\!\left(\frac{\text{median}_{PE} - PE}{\text{median}_{PE}}\right),\quad
s_{yield} = \tanh\!\left(\frac{y - \text{median}_y}{\text{median}_y}\right),\quad
s_{ROE} = \tanh\!\left(\frac{ROE - \text{median}_{ROE}}{|\text{median}_{ROE}|}\right)
$$

Low P/E, high yield, high ROE → positive. Negative or missing P/E → metric skipped. Exact scale factors may be tuned in Phase 5.

Long horizon only (weight 0.35). Module: [[fundamentals.py]].
