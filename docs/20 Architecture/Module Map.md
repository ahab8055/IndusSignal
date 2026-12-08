---
title: Module Map
tags: [architecture, modules, moc]
source: PDR §3
---

# Module Map

| Module | Job | Inputs | Outputs | SRS |
| --- | --- | --- | --- | --- |
| [[db.py]] | SQLite connection, schema, backup, export | SQL / DataFrames | psxbot.db, backups/ | FR-EVAL-03, FR-DATA-04 |
| [[config.py]] | Load/validate settings; normalise weights to sum 1 | config.yaml | Settings dict | NFR-09 |
| [[prices.py]] | OHLCV from CSV, psxdata or synthetic; clean | Symbol, days | Date-indexed DataFrame | FR-DATA-01…05 |
| [[technical.py]] | Indicators; short + long scores with reasons; buy/sell pressure estimate | Prices | Indicator frame, score, reasons, pressure | FR-TECH |
| [[ml_model.py]] | Features, labels, walk-forward training, predict | Indicator frames, all stocks | Probability, accuracy, baseline, edge flag | FR-ML |
| [[news.py]] | Fetch RSS + Google News; filter keywords/date | Watchlist keywords | Headlines w/ date, source, link | FR-NEWS-01, 02 |
| [[sentiment.py]] | Score headlines (keywords or switchable LLM); recency decay | Headlines | Score per stock + market; top 3 headlines | FR-NEWS-03…06 |
| [[llm.py]] | Switchable LLM client, JSON validation, budget cap | Headline titles, provider/model | Scores or None (→ keywords); `llm_spend` rows | FR-NEWS-04, NFR-07, NFR-11 |
| [[macro.py]] | Global factor changes; local inputs; sector sensitivity | config, yfinance | Market score, per-sector score | FR-MACRO |
| [[fundamentals.py]] | Screener values or overrides; score valuation | Symbol, config | Score or None | FR-FUND |
| [[signals.py]] | Weighted combo, action, confidence, stop, target, size; exit/re-entry plan | All factor scores | Signal per stock + horizon, plan | FR-SIG |
| [[backtest.py]] | Simulate technical strategy with costs | Prices, config | Performance stats | FR-EVAL-01, 02 |
| [[tracker.py]] | Log signals; record 5d / 20d returns | Signals, later prices | `signals` table, hit-rate stats | FR-EVAL-03, 04 |
| [[report.py]] | Terminal table, HTML, Markdown | Signals, stats | Files in reports/ | FR-UI-02…04 |
| [[main.py]] | CLI entry; runs pipeline | CLI args | Exit code, reports | FR-UI-01 |
| [[api.py]] | FastAPI JSON API, local only; serves the built web app; on-demand analysis | psxbot.db, psxbot modules | JSON + `user_trades` + user_settings.yaml | FR-UI-06, FR-UI-07 |
| [[web]] | React + TypeScript app (Vite): Today, Stock, Backtest, Paper tracking, Settings | `/api/*` | Pages in the browser | FR-UI-06, FR-UI-07 |
