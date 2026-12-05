---
title: sentiment.py
type: module
status: planned
phase: 4
requirements: [FR-NEWS-03, FR-NEWS-04, FR-NEWS-05, FR-NEWS-06]
tags: [module]
---

# `sentiment.py`

Score headlines via keyword list or Claude; apply recency decay. Output: score per stock + market, top 3 headlines.

- Default: built-in finance keyword list (free, offline).
- LLM scoring, switchable provider: Claude, Gemini, OpenAI, Grok, local Qwen via Ollama. All through one `openai` client with per-provider `base_url` → [[LLM Providers]].
- Default: Ollama `qwen3:8b` (free, offline). Fallback to keywords on error, timeout, bad JSON or budget cap hit.
- JSON output validated against schema; cache records provider + model per headline.
- Monthly $5 cap shared by paid providers; Ollama = $0.
- Formula → [[News Score]].
- Exit check: run completes with `--no-news`; switching model via `--llm` and [[dashboard.py]] Settings page both work.
- Reqs: [[Req - NEWS]].
