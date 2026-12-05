---
title: Req - FUND
tags: [requirements, fundamentals]
source: SRS §3.6
modules: ["[[fundamentals.py]]"]
---

# Fundamentals (FUND)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-FUND-01 | Read P/E, dividend yield, ROE from PSX screener when available | S |
| FR-FUND-02 | User-entered config values win over downloaded ones | M |
| FR-FUND-03 | Score −1…+1. None available → leave factor out, share its weight among others | M |

Implemented by [[fundamentals.py]]. See [[Fundamentals Score]] and [[Signal Scoring]] (missing-factor rule).
