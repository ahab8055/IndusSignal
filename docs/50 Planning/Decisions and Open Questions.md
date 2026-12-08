---
title: Decisions and Open Questions
tags: [planning, decisions]
source: [PDR §9, SRS §6]
---

# Decisions and Open Questions

## Review checklist (PDR §9)
First four need user decision **before Phase 5**.

- [x] Broker chosen; real commission + fees in config.yaml (some levies still placeholder → [[Trading Costs]])
- [x] Risk per trade (default 1%) and max position (default 20%) confirmed
- [x] Default factor weights accepted or changed → [[Signal Scoring]]
- [x] Monthly budget for LLM news scoring agreed ($5, all paid providers)
- [x] Sector sensitivity table checked vs own PSX knowledge — draft approved 2026-12-06, values `TODO: tune` → [[Economic Score]]
- [ ] Every SRS "must" mapped to a module → [[Module Map]], [[Requirements Index]]
- [x] No-look-ahead + walk-forward accepted as accuracy standard
- [x] 3-month paper-tracking gate before real money accepted

## Open questions (SRS §6)
- [x] Which broker, exact commission + fees? → Finqalab ([[Trading Costs]])
- [x] Widen default watchlist to full KSE-30? → No, keep 8; widen later via config
- [x] Monthly budget for LLM news scoring, how much? → $5
- [x] Fundamentals → score mapping? → sector-median + tanh ([[Fundamentals Score]])

## Still open
- [ ] Sales tax rate on commission (15% Sindh assumed) — confirm from contract note
- [ ] PSX / SECP / NCCPL per-trade levies (0.02% placeholder)
- [ ] Current per-token prices of cloud LLM models — Gemini 3.5 Flash-Lite set ($0.30 / $2.50 per 1M, 2026-12-06); others still null
- [x] Draft sector sensitivity table (Phase 4) → done 2026-12-06
- [x] Is PSX historical table already adjusted? → **No**, raw (2026-12-06)
- [x] Does `psxdata.stocks("KSE100")` work? → **Yes** (2026-12-06)

- [ ] Confirm LUCK 2025-04-28 and SYS 2025-06-02 5:1 split ratios (inferred from gaps)
- [ ] Use KMI-30 index as second benchmark for Shariah watchlist?

## Decision log
Append dated entries: `YYYY-MM-DD — decision — why`.

- 2026-12-04 — Tech stack fixed per PDR → [[Tech Stack Decisions]]
- 2026-12-05 — Broker = Finqalab. Backtest uses standard 0.25% (Rs 0.03/share under Rs 12), not 0.15% welcome rate — avoid flattering results → [[Trading Costs]]
- 2026-12-05 — Per-side costs: commission + 15% sales tax on it + CDC 0.0036% (min Rs 5) + 0.02% levy placeholder. Custody + fixed NCCPL fees excluded; returns pre-tax (CGT depends on filer status)
- 2026-12-05 — Risk 1%/trade, max position 20%, default weights, 8-stock watchlist, no-look-ahead + walk-forward, 3-month paper gate — all accepted as PDR defaults
- 2026-12-05 — Fundamentals: metric vs sector median, tanh squash — sectors differ too much for fixed thresholds → [[Fundamentals Score]]
- 2026-12-05 — News LLM switchable: Claude, Gemini, OpenAI, Grok, Ollama. One `openai` client, per-provider base_url — one dep → [[LLM Providers]]
- 2026-12-05 — Default LLM = Ollama `qwen3:8b` (fits 16 GB), keyword fallback; $5/mo cap shared by paid providers; `news_model` column in signals.csv for traceability
- 2026-12-05 — Web UI: Streamlit + Plotly, 127.0.0.1, no login, read-only except `user_settings.yaml`; API keys only in `.env`. Reverses PDR "no server"; FR-UI-06 promoted C → M → [[dashboard.py]]
- 2026-12-05 — Model precedence: `--llm` > `user_settings.yaml` > `config.yaml`. Cloud model list fixed in config; Ollama list live from `ollama list`
- 2026-12-05 — Settings page built in Phase 4 with sentiment.py; other dashboard pages = new Phase 7
- 2026-12-05 — config.yaml / config.py / prices.py not found → all modules `planned`, Phase 1 from scratch
- 2026-12-05 — psxdata prices unadjusted → user-entered `corporate_actions` in config, adjust on read, raw never overwritten; warn on ex_flag / gap > 15% → [[Corporate Actions]]
- 2026-12-05 — KSE-100 history: test `stocks("KSE100")` in Phase 1; fallback one-off CSV + daily close from `indices()`
- 2026-12-05 — psxdata pinned; PSX data personal use only (licence notice)
- 2026-12-05 — Storage = SQLite `data/psxbot.db`, WAL, stdlib sqlite3 + pandas, `schema.sql` + `PRAGMA user_version`, no ORM; replaces CSV + atomic-write plan → [[Storage Schema]]
- 2026-12-05 — Real trades via dashboard form → `user_trades` table (only dashboard write besides settings)
- 2026-12-05 — Daily DB backup (keep 30) + `export` command → [[db.py]]
- 2026-12-05 — Daily archive of headlines + fundamentals from first run; reports state news/fundamentals/long horizon proven only by paper tracking
- 2026-12-05 — Tooling: uv + pyproject + lockfile, ruff, pytest, no mypy; git + private GitHub + Actions; launchd scheduler, skip when no new bar; Telegram failure alert + daily summary (FR-UI-05 → M); stdlib logging 90 days; pydantic for LLM JSON; hand-written backtester; ML metrics JSON, no MLflow; pandas stays → [[Tech Stack Decisions]]
- 2026-12-06 — Watchlist = Shariah-compliant (KMI-30) names: MEBL LUCK OGDC PPL HUBC ENGROH MARI SYS — user preference; verify on each KMI-30 recomposition
- 2026-12-06 — ENGRO → ENGROH: Engro Corp became Engro Holdings Jan 2025; psxdata ENGRO history stops 2025-01-03
- 2026-12-06 — PSX history confirmed **unadjusted**: raw gaps LUCK −79% (2025-04-28), MARI −88% (2024-09-16), SYS −80% (2025-06-02) → adjust on read stays; LUCK + SYS 5:1 splits entered in config (`TODO: confirm`)
- 2026-12-06 — `psxdata.stocks("KSE100")` returns index history → CSV fallback kept only as backup
- 2026-12-06 — psxdata pinned `==1.2.0` (latest on PyPI); Python `==3.11.*`
- 2026-12-06 — Corporate-action code kept in `prices.py` (~40 lines), no `corporate.py`
- 2026-12-06 — Local git only (branch `phase-1`); GitHub repo + push deferred by user; CI file written
- 2026-12-06 — `ex_flag` warning deferred until screener is used (Phase 5); Phase 1 warns on gap > 15% only
- 2026-12-06 — Technical score rules fixed (equal-weight parts, RSI contrarian) → [[technical.py]]. SRS gave parts, not formulas
- 2026-12-06 — Backtest: all-cash integer shares, D+1 open fills, stop-before-target, gap fills at open → [[backtest.py]]
- 2026-12-06 — `costs.unconfirmed` list in config drives the backtest warning (YAML comments aren't readable)
- 2026-12-09 — Web UI rebuilt: React + FastAPI ([[api.py]], [[web]]) replaces Streamlit [[dashboard.py]]; `streamlit` + `plotly` removed. Still 127.0.0.1, no login, single user
- 2026-12-09 — "No run button, read-only dashboard" (2026-12-05) reversed: web app has Analyze (any PSX symbol, max 10 per run, one run at a time) and watchlist editing → `user_settings.yaml` (FR-UI-07)
- 2026-12-09 — "How many buy / sell" = estimated buy vs sell pressure from daily bars (FR-TECH-05). PSX publishes no free buyer/seller counts; UI labels it an estimate. Counting app users rejected (multi-user stays out of scope)
- 2026-12-09 — "When to sell / buy again" = levels + conditions + typical holding days from backtest (FR-SIG-07). No date forecast, no new model: ML factor fails its own edge gate
- 2026-12-09 — On-demand runs never train the ML model (`allow_train=False`): a hand-picked subset would replace the watchlist model. They use the newest saved model or run with ML off
- 2026-12-09 — `daily` now skips only when every stock it would analyse is already logged for the bar (was: any row), so an on-demand run cannot cancel the scheduled run
- 2026-12-09 — On-demand signals go into `signals` like scheduled ones and count in paper tracking. Stocks outside the watchlist get no news factor; added ones get market-wide news until keywords are put in `config.yaml`
- 2026-12-09 — No login, so API guards: Host header must be 127.0.0.1/localhost (DNS rebinding), no CORS, JSON-only writes, symbols checked against the PSX screener list
- 2026-12-06 — First backtests trail buy-and-hold badly; kept as honest baseline, not tuned
- 2026-12-06 — ML label = D+1 open → D+5 close beats round-trip cost on a Rs 200k trade; matches backtest fills
- 2026-12-06 — Walk-forward trains only on rows whose label date < block start (purge label overlap)
- 2026-12-06 — Baseline = training majority class; leak alarm at accuracy > 70%
- 2026-12-06 — First live ML run has no edge (55.3% vs 66.5%) → ML factor unavailable; not tuned
- 2026-12-06 — Added scikit-learn + joblib (slow install on user network; user runs installs themselves)
- 2026-12-06 — Sector sensitivity: 6 sectors (banks, cement, exploration, power, fertilizer, technology) × brent/usdpkr/spx/gold/dxy/rate_cut; replaces market direction per sector; SBP part = 0.3 × −trend × rate_cut. Market: brent/usdpkr/gold/dxy −1, spx +1. Draft approved by user → [[Economic Score]]
- 2026-12-06 — Thin `analyze` in Phase 4 (factor scores only) so exit check `analyze --no-news` runs; Phase 5 adds signals
- 2026-12-06 — Headlines fanned out: one row per (link, symbol), sector/market stories copied to each stock; scoring = `WHERE symbol=?`
- 2026-12-06 — LLM scores batches of 20 unique titles; paid model with `null` price is never called (cap can't be enforced)
- 2026-12-06 — Google News queries carry `(Pakistan OR PSX)` filter; bare `PPL` / `power` keywords dropped — matched US utility + cricket headlines
- 2026-12-06 — Deps added: openai, feedparser (safe parsing of untrusted XML), yfinance, streamlit
- 2026-12-06 — Interim news model = `gemini/gemini-3.5-flash-lite` (set in `user_settings.yaml`) until Qwen is downloaded; config default stays Ollama. Model id checked against live `/models` list. First run: 100 headlines, 5 calls, $0.002
- 2026-12-06 — Fundamentals = P/E + dividend yield vs screener sector median (≥ 3 peers); **ROE skipped**, screener has none — user decision
- 2026-12-06 — `signal_overrides`: per stock, optional `horizon`, `note` required (validated) — user decision
- 2026-12-06 — Entry price = last adjusted close; BUY without ATR downgraded to HOLD with note
- 2026-12-06 — `demo` = technical-only signals (news/macro/fundamentals/ML off) so it stays offline; report prefixed `demo_`
- 2026-12-06 — Report warnings section filled by a logging handler that captures WARNING+ during the run
- 2026-12-06 — `signals` upsert on (date, symbol, horizon): same-day rerun replaces; `shares` not stored (reversed 2026-12-08, see below)

## Still open (Phase 5)
- [x] Brent `BZ=F` gave no yfinance data on 2026-12-06 — transient (yfinance cookie timeouts); worked on retry, ticker kept
- 2026-12-06 — Signals + reports dated by latest price bar, not run date → exact "no new bar" skip; old run-dated rows (2026-12-06) deleted
- 2026-12-06 — Separate `daily` command (analyze stays manual); launchd Mon–Fri 17:30 PKT, installed — user decision
- 2026-12-06 — Telegram built now, token later — user decision; plain text messages, token never logged
- 2026-12-06 — Incremental price fetch (last stored bar − 10 days) to meet NFR-01; parallel fetch not needed yet
- 2026-12-06 — evaluate: SELL scored as drop avoided; costs = round trip on Rs 200k (account × max position)
- 2026-12-08 — Phase 7: schema v2 stores `reasons` (JSON) + `shares` in `signals` so the Today page can show them; v1 DBs migrated in `db.connect`
- 2026-12-08 — Backtest page recomputes equity curves from DB prices (pure `backtest.run`, nothing saved); `backtest_runs` shown as history only
- 2026-12-08 — Dashboard pages = sidebar radio in one `dashboard.py` (AppTest-friendly) not `st.navigation`; Plotly added for candlesticks
- 2026-12-08 — Paper tracking uses `tracker.evaluate(fill=False)` so the dashboard never writes returns; record-my-trade links the latest matching signal on/before the trade date
- 2026-12-08 — Cross-platform scheduler `main.py schedule` (stdlib loop, no new dependency) so the bot can be shared beyond macOS — user request; launchd plist stays as optional Mac alternative. Run time is Pakistan time whatever the machine's timezone
- 2026-12-08 — launchd removed entirely (job booted out, plist deleted) — user decision; supersedes 2026-12-05 "launchd scheduler". Trade-off accepted: scheduler process must be kept running, no auto-start after reboot
- 2026-12-08 — `Makefile` as single entry point for all commands; `make start` runs scheduler + dashboard. Not native on Windows → README keeps the `uv run` commands
- 2026-12-08 — Phase 8: repo pushed to **private** GitHub `ahab8055/IndusSignal`; `main` created from `phase-7` as default branch; sharing = owner invites collaborators. No LICENSE yet (decide before any public release). Default `news_llm` stays `ollama/qwen3:8b`; without Ollama it falls back to keywords after one timeout
- 2026-12-08 — **Open source**: repo made public under MIT — user decision. Author email left in commit history, docs vault + config published as-is (both user choices after review). History scanned first: no keys, `.env`, DB or logs on any branch
