---
title: main.py
type: module
status: tested
phase: 1
requirements: [FR-UI-01]
tags: [module]
---

# `main.py`

CLI entry point; runs pipeline. Output: exit code, reports.

- Commands → [[CLI]].
- Phase 6 adds `evaluate`, `launchd` job, Telegram failure alert + daily summary → [[Build Plan]].
- `export <table>` → CSV ([[db.py]]). Run log `logs/run_YYYY-MM-DD.log` via stdlib `logging`, 90 days kept.
- Every report states: news, fundamentals + long horizon proven only by paper tracking.
- Reqs: [[Req - UI]].
