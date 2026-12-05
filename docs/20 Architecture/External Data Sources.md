---
title: External Data Sources
tags: [architecture, data]
source: SRS §5
---

# External Interfaces and Data Sources

All inputs free or from user config. Paid vendors = upgrade path.

| Interface | Source | Data | Access | Risk |
| --- | --- | --- | --- | --- |
| PSX prices | [psxdata](https://github.com/psxdata/psxdata) (PSX data portal), **pinned version** | Daily OHLCV (**unadjusted**), screener snapshot incl. `ex_flag`, index constituents | Free, no key; **personal use only** (PSX licence notice) | Alpha (PyPI 1.2.0 vs changelog 1.5.0); breaks on PSX site change |
| KSE-100 history | `psxdata.stocks("KSE100")` — untested; fallback: one-off CSV + daily close from `indices()` snapshot | Index close | Free | No documented history function |
| Corporate actions | `config.yaml` (user) | Bonus / split / right / dividend ratios | Manual | Missed entry → warned via ex_flag / gap → [[Corporate Actions]] |
| Alerts | Telegram Bot API | Failure alert, daily summary | Free; token in `.env` | — |
| Global markets | yfinance | Brent, USD/PKR, S&P 500, gold, DXY | Free, no key | Rate limits; gaps |
| News | RSS (Business Recorder, Dawn, Express Tribune) + Google News RSS | Headlines, links, dates | Free | Feed URLs change; headlines only |
| LLM scoring | Anthropic, Google Gemini, OpenAI, xAI Grok (OpenAI-compatible APIs); Ollama local | Sentiment, impact, horizon per headline | Cloud paid ($5/mo cap); Ollama free | Cost; must be optional → [[LLM Providers]] |
| Local economic inputs | config.yaml (user) | SBP rate, rate trend, CPI, IMF status | Manual | Goes stale |
| Licensed data (later) | PSX-authorised vendors e.g. Capital Stake | Real-time quotes, financials | Paid licence | Cost |
| Output | reports/, data/psxbot.db, logs/ | HTML + MD reports, SQLite DB, run logs | Filesystem | DB loss → daily backups |

References: [PSX data services / licensed vendors](https://www.psx.com.pk/psx/product-and-services/data-services-vending).

Consumers: [[prices.py]], [[macro.py]], [[news.py]], [[sentiment.py]], [[fundamentals.py]].
