---
title: Project Status
tags: [planning, status]
updated: 2026-12-09
---

# Project Status

> [!info] As of 2026-12-06
> **Phase 1 done** (branch `phase-1`, local git only): [[config.py]], [[db.py]], [[prices.py]], [[main.py]], `synthetic.py`, `schema.sql` — `tested`. 32 tests + ruff green; `main.py demo` runs offline; live fetch of 8 stocks + KSE100 works.
> **Exit check passed 2026-12-06:** 5 ENGROH closes match broker app. CI deferred until GitHub repo exists (user).
> **Phase 2 done** (branch `phase-2`): [[technical.py]], [[backtest.py]], `costs.py`, `main.py backtest` — `tested`, 48 tests. **Exit check passed 2026-12-06:** RSI14 + SMA50 (+ SMA9) for LUCK, ENGROH, MEBL match TradingView exactly.
> **Phase 3 done** (branch `phase-3`): [[ml_model.py]] `tested`, 58 tests. Live walk-forward 55.3% vs baseline 66.5% → ML off (edge gate working). **Exit check:** accuracy shown next to baseline ✅; planted-leak test catches leak ✅.
> **Phase 4 built** (branch `phase-4`): [[news.py]], [[sentiment.py]], [[llm.py]], [[macro.py]] `tested`; [[dashboard.py]] Settings page `written`; thin `main.py analyze [--no-news] [--no-macro] [--llm]` prints factor scores + top 3 headlines. 99 tests. Sector sensitivity table drafted + approved by user.
> **Exit check:** `analyze --no-news` ✅; top headlines sensible (keywords) ✅; dashboard on 127.0.0.1 ✅; Qwen $0 run pending (model not downloaded yet; Gemini 3.5 Flash-Lite in use, live run OK, $0.002); switching model from Settings page in browser — user to confirm.
> **Phase 5 built** (branch `phase-5`): [[fundamentals.py]], [[signals.py]], [[tracker.py]], [[report.py]] `tested`; `analyze` = full pipeline → signals table + dated report; `demo` writes full report offline (AC-1). 125 tests. 666-share worked example is a test (AC-6).
> First live run 2026-12-06: no BUY; LUCK long + SYS long SELL. Brent ticker `BZ=F` returned no data (scored 0).
> **Exit check:** demo report offline ✅; "every BUY has reasons, stop, size you agree with" — user to review demo/live reports.
> **Phase 6 built** (branch `phase-6`): `main.py daily` + `evaluate`, [[alerts.py]] (Telegram), incremental price fetch, log pruning, backups. launchd job installed (Mon–Fri 17:30 PKT). 135 tests. NFR-01: 20 stocks 4:00 warm (5:13 cold first run).
> **Exit check pending (user):** Telegram token + chat id → summary arrives; network off → failure alert; 5 unattended trading days. AC-8 after 60 trading days logged.
> **Phase 7 built** (branch `phase-7`): [[dashboard.py]] `tested` — Today, Stock, Backtest, Paper tracking, Settings. Schema v2 (`signals.reasons`, `signals.shares`), Plotly added. 141 tests. All pages render on a copy of the real DB.
> **Exit check pending (user):** click every page in browser on real data; record + check one trade. Signals logged before 2026-12-08 show no reasons/shares (next `daily` fills them).
> **Scheduler in project** (2026-12-08): `main.py schedule` runs `daily` Mon–Fri 17:30 PKT on any OS; live smoke run OK (16 signals for 2026-12-08, schema v2 applied to real DB). launchd job uninstalled + plist deleted (user decision); `Makefile` added, `make start` = scheduler + dashboard. **Scheduler must be left running** (`make start`) or daily runs stop. 142 tests.
> **Phase 8 built** (2026-12-08): shareable. Phase 7 + scheduler committed; clean clone passes `make setup/check/demo` + live `analyze` with no `.env`; README quick start; private GitHub repo `ahab8055/IndusSignal`, branch `main`, CI on push.
> **Open source** (2026-12-08, user decision): repo **public**, MIT license. Commit history keeps the author's email (user chose); docs vault, broker costs and example account size published as-is.
> **Exit check pending (user):** a second person clones and runs `make setup && make start`.
> **Web app built** (2026-12-09, branch `phase-9-web-app`): [[api.py]] + [[web]] `tested` replace Streamlit [[dashboard.py]] (deleted). New: search any PSX stock + Analyze on demand, watchlist editing, buy/sell pressure estimate (FR-TECH-05), sell / buy-again plan (FR-SIG-07), FR-UI-07. 153 tests; web build + type check in CI. Checked in a browser on a copy of the real DB: all 5 pages, live on-demand run for FFC (49 s). Setup now needs Node 22; app on http://127.0.0.1:8000.
> **Exit check pending (user):** `make setup && make start`, click every page on the real DB, analyze one new stock, record one trade.
> Next: **go-live gate** (3-month paper tracking).

Live module table: ![[Vault Dashboard.base#Modules]]

> [!todo] Keep current
> When a phase exit check passes, update module `status` property (`planned` → `written` → `tested`) and `updated` here.
