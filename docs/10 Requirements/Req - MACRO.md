---
title: Req - MACRO
tags: [requirements, macro]
source: SRS §3.5
modules: ["[[macro.py]]"]
---

# Economic and global factors (MACRO)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-MACRO-01 | Download 20-day changes: Brent crude, USD/PKR, S&P 500, gold, US Dollar Index | M |
| FR-MACRO-02 | Read SBP policy rate, rate trend, inflation, IMF status from config | M |
| FR-MACRO-03 | Market-wide score + per-sector score using sector sensitivity table in config | M |
| FR-MACRO-04 | Fall back to score 0 with warning when global data can't download | M |

Implemented by [[macro.py]]. Formula → [[Economic Score]].
