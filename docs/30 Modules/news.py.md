---
title: news.py
type: module
status: planned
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
