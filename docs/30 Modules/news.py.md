---
title: news.py
type: module
status: tested
phase: 4
requirements: [FR-NEWS-01, FR-NEWS-02]
tags: [module]
---

# `news.py`

Fetch RSS + Google News; filter by watchlist keywords + date. Output: headlines w/ date, source, link.

- Feeds: Business Recorder, Dawn, Express Tribune, Google News RSS.
- Tag scope: company / sector / market.
- Headlines = untrusted data (NFR-07).
- Feeds dead → factor drops out with warning, not 0.
- Reqs: [[Req - NEWS]]. Next: [[sentiment.py]].

## Built (Phase 4, 2026-12-06)
- `fetch` (RSS + one Google News query per company, `(kw…) (Pakistan OR PSX) when:7d`; 1 s pause per Google query to avoid 429), `tag` (word-boundary keywords from `companies` / `sector_keywords` / `market_keywords` in config; company > sector > market), `store`, `collect`.
- Storage fan-out: one `headlines` row per (link, symbol); cached `score`/`news_model` survive re-fetch.
- Google News publisher suffix stripped from titles; `source` = real publisher.
- All feeds dead → `collect` returns False → news factor `n/a`, not 0.
