---
title: Build Plan
tags: [planning]
source: PDR §8
---

# Build Plan with Claude Code

Seven phases (Phase 7 added 2026-12-05), one Claude Code session per phase. Commit after each. Don't start next until exit check passes. Claude Code writes + tests; user reviews, runs on live data, makes trading-rule decisions.

**Setup (once):** `git init`, put SRS + PDR in `docs/`, write `CLAUDE.md` telling Claude Code: read them, Python 3.11, tests for every module, never place orders, never commit `.env`.

| Phase | Ask Claude Code | Exit check (user verifies) | Modules |
| --- | --- | --- | --- |
| 1. Data | `git init` + private GitHub + Actions (ruff, pytest); `uv` project; db.py + schema.sql; prices.py (raw store, adjust on read); test whether PSX history already adjusted + `stocks("KSE100")`; demo on synthetic data | `python main.py demo` runs; live ENGRO prices match broker closes; bonus-adjust unit test passes | [[db.py]], [[prices.py]], [[config.py]], [[main.py]] |
| 2. Technical + backtest | technical.py + backtest.py per FR-TECH, FR-EVAL-01/02, indicator tests | RSI + SMA spot-check vs TradingView/broker; backtest includes costs | [[technical.py]], [[backtest.py]] |
| 3. ML model | ml_model.py w/ walk-forward, baseline, no-edge switch, no-look-ahead test | Report shows OOS accuracy next to baseline; test fails on deliberate leak | [[ml_model.py]] |
| 4. News + macro | news.py, sentiment.py (switchable LLM, Ollama default), macro.py; dashboard Settings page (model picker + spend). User reviews sector sensitivity table first | Top headlines sensible; run completes with `--no-news`; model switch works from `--llm` and Settings page | [[news.py]], [[sentiment.py]], [[macro.py]], [[dashboard.py]] |
| 5. Signals + reports | signals.py, tracker.py, report.py per PDR §4; worked example = test | Every BUY has reasons, stop, size user agrees with | [[signals.py]], [[tracker.py]], [[report.py]], [[fundamentals.py]] |
| 7. Dashboard | Remaining dashboard pages: Today, Stock, Backtest, Paper tracking (Plotly) | All pages load from real output; nothing written except user_settings.yaml | [[dashboard.py]] |
| 6. Schedule + track | `evaluate` command + cron / Task Scheduler guide | Runs daily unattended; after 60 trading days, evaluate reports hit rate | [[main.py]], [[tracker.py]] |

Detailed tasks, tests + prompts per phase → [[Implementation Plan]]. Habits → [[Claude Code Working Habits]]. Final gate → [[Acceptance Criteria]].

> [!note] fundamentals.py phase
> PDR's phase table doesn't name [[fundamentals.py]]; placed in Phase 5 here since signals need it. Adjust if decided otherwise.
