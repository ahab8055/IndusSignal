---
title: Req - DATA
tags: [requirements, data]
source: SRS §3.1
modules: ["[[prices.py]]"]
---

# Data collection (DATA)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-DATA-01 | Download daily OHLCV history for every watchlist stock, ≥ days set in config | M |
| FR-DATA-02 | Use local CSV for a stock instead when one exists in `data/csv` | M |
| FR-DATA-03 | Drop rows source marks as anomalies, remove duplicate dates, sort by date | M |
| FR-DATA-04 | Cache downloads so same-day rerun doesn't redownload | S |
| FR-DATA-05 | Synthetic price data in demo mode → full pipeline testable offline | M |
| FR-DATA-06 | Download KSE-100 index history as market benchmark | S |

Implemented by [[prices.py]]. Price adjustment (not in SRS, added 2026-12-05) → [[Corporate Actions]]. Verified by [[Acceptance Criteria|AC-1, AC-2]]. Source: [[External Data Sources]].
