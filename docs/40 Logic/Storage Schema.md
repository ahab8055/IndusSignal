---
title: Storage Schema
aliases: [signals.csv Schema]
tags: [logic, storage]
source: user decision 2026-12-05 (replaces PDR §5 signals.csv)
requirements: [FR-EVAL-03, FR-EVAL-04, FR-DATA-04, FR-DATA-06]
---

# Storage Schema — `data/psxbot.db` (SQLite)

One SQLite file, **WAL mode**: pipeline writes while [[dashboard.py]] reads. Stdlib `sqlite3` + `pandas.read_sql`; schema in `schema.sql`; version in `PRAGMA user_version`. No ORM, no migration tool. Owner: [[db.py]].

> [!important] `signals` is the most important table
> Only record of how good the bot really is. Protected by daily backups → [[db.py]].

| Table | Key columns | Written by |
| --- | --- | --- |
| `prices` | symbol, date, open, high, low, close, volume, is_anomaly, source — **raw, never adjusted** | [[prices.py]] |
| `index_prices` | index (KSE100), date, close | [[prices.py]] |
| `corporate_actions` | symbol, ex_date, type (bonus/split/right/dividend), ratio or amount — mirrored from `config.yaml` each run | [[prices.py]] |
| `headlines` | id, fetched_at, published_at, source, title, link, symbol, scope, score, news_model | [[news.py]], [[sentiment.py]] |
| `fundamentals_snapshots` | date, symbol, pe, dividend_yield, roe, source (screener/override) | [[fundamentals.py]] |
| `macro_inputs` | date, key, value, source | [[macro.py]] |
| `signals` | see below | [[tracker.py]] |
| `user_trades` | id, signal_id, date, symbol, action, shares, price, note | [[dashboard.py]] form |
| `llm_spend` | date, provider, model, tokens_in, tokens_out, usd | [[sentiment.py]] |
| `backtest_runs` | run_id, run_at, symbol, params (JSON), stats (JSON), costs_version | [[backtest.py]] |

Adjusted prices computed **on read** from `prices` + [[Corporate Actions]] → fixing a wrong ratio = edit config, no re-download.

`headlines` + `fundamentals_snapshots` archived daily from first run → future backtests of news + fundamentals possible (no free history exists today).

## `signals` columns

| Column | Type | Example |
| --- | --- | --- |
| id | integer | 1042 |
| date | date | 2026-12-04 |
| symbol | text | LUCK |
| horizon | short / long | short |
| action | BUY / HOLD / SELL | BUY |
| score | number −1…1 | 0.41 |
| confidence | High / Medium / Low | Medium |
| price | PKR | 1,050.00 |
| stop, target | PKR | 1,010.00, 1,130.00 |
| factor_scores | JSON | {"technical":0.6,"news":0.2,…} |
| model_version | text | ml_2026-11-30 |
| news_model | provider/model or `keywords` | ollama/qwen3:8b |
| ret_5d, ret_20d | %, filled later | 2.3 |
| reasons | JSON list (v2, 2026-12-08) | ["RSI rising from 35"] |
| shares | integer, BUY only (v2) | 666 |

Schema v2 (Phase 7): `db.connect` adds `reasons`, `shares` to an existing v1 DB with `ALTER TABLE`; older rows stay NULL.

What you actually did → `user_trades` (was `user_action` column in old CSV design).
