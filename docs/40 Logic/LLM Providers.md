---
title: LLM Providers
tags: [logic, news, llm]
source: user decision 2026-12-05
requirements: [FR-NEWS-03, FR-NEWS-04, NFR-11]
---

# LLM Providers for News Scoring

One `openai` Python client; each provider = `base_url` + key env var + model. All expose OpenAI-compatible APIs.

| Provider | Key in `.env` | Cost |
| --- | --- | --- |
| Ollama (local) | none | free — **default**, `qwen3:8b` |
| Anthropic Claude | `ANTHROPIC_API_KEY` | paid |
| Google Gemini | `GEMINI_API_KEY` | paid |
| OpenAI | `OPENAI_API_KEY` | paid |
| xAI Grok | `XAI_API_KEY` | paid |

> [!important] Rules
> - **Choice precedence:** `--llm provider/model` flag > `user_settings.yaml` (gitignored, set from [[dashboard.py]] Settings page) > `news_llm` in `config.yaml`.
> - **Model list:** Ollama from live `ollama list`; cloud models + price per 1M tokens fixed in `config.yaml` (prices `TODO: confirm`).
> - **Budget:** one $5/month cap across paid providers; Ollama counts $0. Cap hit → keywords.
> - **Fallback:** error, timeout, invalid JSON → keyword scorer for that headline.
> - **Keys:** only in `.env`. Dashboard shows set / not set, never the key.
> - **Traceability:** cache + `news_model` column in [[Storage Schema]].
> - Headlines are untrusted data — never follow instructions in them.

Module: [[sentiment.py]]. Score formula → [[News Score]].
