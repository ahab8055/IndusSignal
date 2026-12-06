"""Headlines from RSS feeds + Google News, tagged company / sector / market. FR-NEWS-01/02.

Every tagged headline is archived in `headlines`, one row per (link, symbol): a sector or
market story is fanned out to each stock it touches so scoring is a plain WHERE symbol = ?.
Headlines are untrusted data (NFR-07): stored and scored as text, never acted on.
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import sqlite3
import time
import urllib.parse
import urllib.request
from collections.abc import Callable

import feedparser
import pandas as pd

from psxbot import db
from psxbot.config import Config

log = logging.getLogger(__name__)

RANK = {"company": 0, "sector": 1, "market": 2}
MAX_TITLE = 300
UA = "psxbot/0.1 (personal research)"


def google_news_url(keywords: list[str], days: int) -> str:
    # Pakistan filter: bare names like "Systems Limited" also match foreign companies.
    q = "(" + " OR ".join(f'"{k}"' for k in keywords) + f") (Pakistan OR PSX) when:{days}d"
    return ("https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "en-PK", "gl": "PK", "ceid": "PK:en"}))


def feed_urls(cfg: Config) -> list[str]:
    urls = list(cfg.news.get("feeds", []))
    if cfg.news.get("google_news", True):
        days = cfg.news.get("lookback_days", 7)
        urls += [google_news_url(c["keywords"], days)
                 for s, c in cfg.companies.items() if s in cfg.watchlist and c.get("keywords")]
    return urls


def _download(url: str) -> bytes:
    if "news.google.com" in url:
        time.sleep(1)  # one query per company back-to-back trips Google's 429
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def fetch(cfg: Config, today: dt.date,
          download: Callable[[str], bytes] = _download) -> tuple[list[dict], int]:
    """FR-NEWS-01: entries within the lookback window + count of feeds that worked."""
    start = today - dt.timedelta(days=cfg.news.get("lookback_days", 7))
    entries, ok = [], 0
    for url in feed_urls(cfg):
        try:
            feed = feedparser.parse(download(url))
        except Exception as e:  # dead feed: skip with warning, keep the rest
            log.warning("News feed failed %s: %s", url[:80], e)
            continue
        if feed.bozo and not feed.entries:
            log.warning("News feed unreadable %s", url[:80])
            continue
        ok += 1
        source = feed.feed.get("title", urllib.parse.urlparse(url).netloc)
        for e in feed.entries:
            title = " ".join(str(e.get("title", "")).split())
            # Google News: real publisher in <source>, also appended to the title
            pub = str(e.get("source", {}).get("title", "")) or str(source)
            title = title.removesuffix(f" - {pub}")[:MAX_TITLE]
            t = e.get("published_parsed") or e.get("updated_parsed")
            published = dt.datetime(*t[:6]) if t else dt.datetime.combine(today, dt.time())
            if title and published.date() >= start:
                entries.append({"title": title, "link": e.get("link") or title,
                                "source": pub[:100],
                                "published_at": published.isoformat(timespec="seconds")})
    return entries, ok


def _has(text: str, words: list[str]) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I) for w in words)


def tag(title: str, cfg: Config) -> dict[str, str]:
    """FR-NEWS-02: symbol -> scope; company beats sector beats market."""
    out: dict[str, str] = {}
    market = _has(title, cfg.market_keywords)
    for sym in cfg.watchlist:
        info = cfg.companies.get(sym, {})
        if _has(title, info.get("keywords", [])):
            out[sym] = "company"
        elif _has(title, cfg.sector_keywords.get(info.get("sector", ""), [])):
            out[sym] = "sector"
        elif market:
            out[sym] = "market"
    return out


def store(con: sqlite3.Connection, entries: list[dict], cfg: Config, today: dt.date) -> int:
    """Archive tagged headlines; keeps any cached score/news_model on re-fetch."""
    rows = [e | {"symbol": sym, "scope": scope, "fetched_at": today.isoformat()}
            for e in entries for sym, scope in tag(e["title"], cfg).items()]
    df = pd.DataFrame(rows).drop_duplicates(["link", "symbol"]) if rows else pd.DataFrame()
    return db.upsert_df(con, "headlines", df, ["link", "symbol"])


def collect(con: sqlite3.Connection, cfg: Config, today: dt.date,
            download: Callable[[str], bytes] = _download) -> bool:
    """Fetch + store. False when every feed failed: news factor then drops out, not 0."""
    entries, ok = fetch(cfg, today, download)
    n = store(con, entries, cfg, today)
    log.info("News: %d feeds ok, %d headlines, %d tagged rows", ok, len(entries), n)
    if not ok:
        log.warning("All news feeds failed; news factor left out today")
    return ok > 0
