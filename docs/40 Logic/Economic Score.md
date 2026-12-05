---
title: Economic Score
tags: [logic, macro]
source: PDR §4
requirements: [FR-MACRO-01, FR-MACRO-02, FR-MACRO-03, FR-MACRO-04]
---

# Economic Score

Each global factor's 20-day % change → $\tanh(\text{change} / 5\%)$.

- **Market part**: average of these, each × (+1 or −1) for its effect direction.
- **Sector part**: multiply by sector sensitivity (config table).
- **SBP rate trend**: adds ±0.3.

Globals: Brent, USD/PKR, S&P 500, gold, DXY. Download fail → 0 + warning.

> [!caution] Stale inputs
> Manual values (SBP rate, CPI, IMF status) show last-updated date; warning after 45 days.

Module: [[macro.py]]. Weights: short 0.10, long 0.20.
