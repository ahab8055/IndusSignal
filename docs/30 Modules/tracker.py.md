---
title: tracker.py
type: module
status: planned
phase: 5
requirements: [FR-EVAL-03, FR-EVAL-04]
tags: [module]
---

# `tracker.py`

Log every signal; record actual return after 5 and 20 trading days. Output: `signals` table, hit-rate stats.

- Writes [[Storage Schema|signals table]] — the only record of real bot quality.
- `evaluate` command reads it (AC-8, after 60 trading days). Your real trades live in `user_trades` (dashboard form).
- Reqs: [[Req - EVAL]].
