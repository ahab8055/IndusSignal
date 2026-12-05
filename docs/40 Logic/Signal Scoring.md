---
title: Signal Scoring
tags: [logic, signals]
source: PDR §4
requirements: [FR-SIG-01, FR-SIG-02, FR-FUND-03]
---

# Signal Scoring

Each factor gives score $s \in [-1, +1]$ (−1 bearish, +1 bullish). Per horizon, combined score = weighted average over **available** factors only:

$$
S = \frac{\sum_{i \in A} w_i s_i}{\sum_{i \in A} w_i}
$$

$A$ = factors available for that stock today. ML model with no edge counts as **unavailable** → [[ML Score]]. Missing factor never pulls score toward 0.

## Default weights (config.yaml)

| Horizon | Technical / trend | ML | News | Economic | Fundamentals |
| --- | --- | --- | --- | --- | --- |
| Short | 0.40 | 0.25 | 0.25 | 0.10 | — |
| Long | 0.30 | — | 0.15 | 0.20 | 0.35 |

## Action
- **BUY** if $S > 0.25$
- **SELL** if $S < -0.25$
- else **HOLD**

Next: [[Confidence]] → [[Risk and Position Sizing]]. Factor inputs: [[ML Score]], [[News Score]], [[Economic Score]], [[Fundamentals Score]], technical from [[technical.py]].
