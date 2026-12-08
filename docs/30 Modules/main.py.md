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

## Phase 6 (2026-12-06)
- `daily`: live pipeline; skips when `signals` already has the latest bar date; KSE-100 refresh; backup; Telegram summary; any exception → failure alert, exit 1.
- `evaluate`: `tracker.evaluate` table + days logged (AC-8 needs ≥ 60).
- Signals + reports dated by **latest price bar**, not run date.
- Log files older than 90 days pruned at start.
- launchd job (removed 2026-12-08, replaced by `schedule`).

## Scheduler in project (2026-12-08)
- `schedule [--at HH:MM]`: stdlib loop, checks every 30 s, starts `daily` as a fresh subprocess Mon–Fri at/after the time in **Pakistan time** (fixed UTC+5, no tzdata needed on Windows). One attempt per day; late start or wake from sleep still runs. Works on macOS, Windows, Linux.
- launchd job + plist removed 2026-12-08 (user decision): scheduling lives only in the project. `Makefile` wraps every command; `make start` = scheduler + dashboard.

## Changed (2026-12-09)
- `_live(..., allow_train=True)` passes through to [[ml_model.py]]. `daily` skips only when every stock it would analyse is already logged for the bar, so an on-demand run cannot cancel it.
