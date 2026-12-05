---
title: Req - NEWS
tags: [requirements, news]
source: SRS §3.4
modules: ["[[news.py]]", "[[sentiment.py]]"]
---

# News and sentiment (NEWS)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-NEWS-01 | Collect headlines from configured RSS feeds + Google News per company keywords | M |
| FR-NEWS-02 | Tag each headline: company, sector, or whole market | M |
| FR-NEWS-03 | Score sentiment −1…+1 with built-in finance keyword list | M |
| FR-NEWS-04 | With API key set, score with Claude instead, structured JSON | S |
| FR-NEWS-05 | Recency weight (half-life 3 days); ignore older than lookback window | M |
| FR-NEWS-06 | Show top 3 highest-impact headlines per stock in report | M |

FR-NEWS-01/02 → [[news.py]]. FR-NEWS-03…06 → [[sentiment.py]]. Formula → [[News Score]].
