---
title: Acceptance Criteria
tags: [requirements, acceptance]
source: SRS §6
---

# Acceptance Criteria (v1.0)

v1.0 accepted when all technical checks pass, **then** 3-month paper-tracking period completes. Real money only after.

| # | Criterion | Checks |
| --- | --- | --- |
| AC-1 | `python main.py demo` runs offline end-to-end, writes report | FR-DATA-05, FR-UI-01…03 |
| AC-2 | `python main.py analyze` → signals for all 8 default stocks from live PSX data, with reasons | FR-DATA-01, FR-TECH, FR-SIG |
| AC-3 | All unit tests pass incl. no-look-ahead test | NFR-05, NFR-08 |
| AC-4 | ML accuracy in report is out-of-sample, next to baseline; model switches off with no edge | FR-ML-03, FR-ML-04, NFR-04 |
| AC-5 | News or global data off/unavailable → run still finishes, shows gap | FR-MACRO-04, NFR-02 |
| AC-6 | No BUY sizes a position risking > configured % of account | FR-SIG-04, FR-SIG-05 |
| AC-7 | Backtest includes costs, shown next to buy-and-hold | FR-EVAL-01, FR-EVAL-02 |
| AC-8 | After 60 trading days logged, `evaluate` reports hit rate + avg return per horizon | FR-EVAL-03, FR-EVAL-04 |
| AC-9 | Go-live: over 3 months tracking, short-term BUY signals beat KSE-100 after costs. **User decides.** | Business goal |

Related: [[Build Plan]] exit checks map onto these. Open items → [[Decisions and Open Questions]].
