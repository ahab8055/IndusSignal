---
title: Users and Environment
tags: [overview]
source: [SRS §2.1, §2.2]
---

# Users and Environment

| Role | Who | Does |
| --- | --- | --- |
| Trader | Project owner | Reads signals, places trades with broker, updates manual economic inputs, sets risk limits |
| Developer | Project owner + Claude Code | Builds, tests, maintains code |
| Bot | Software | Collects data, analyses, writes signals + reports, logs results |

## Operating environment
- Python **3.11+** (required by `psxdata`)
- Windows / macOS / Linux; terminal or daily schedule (cron / Windows Task Scheduler)
- Internet: `dps.psx.com.pk`, Yahoo Finance, news sites → [[External Data Sources]]
- Optional LLM keys in `.env` (Anthropic, Gemini, OpenAI, xAI). Ollama + `qwen3:8b` for free local scoring (16 GB Apple Silicon OK) → [[LLM Providers]]

Run happens after PSX close; timetable (incl. shorter Friday session) sets run time.
