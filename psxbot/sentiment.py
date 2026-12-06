"""Headline scores (keywords or LLM) -> per-stock News Score + top 3. FR-NEWS-03..06.

Formula: docs/40 Logic/News Score.md. Weight = 0.5^(age/3) x scope (1 / 0.5 / 0.25).
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import sqlite3
from typing import Any

import pandas as pd

from psxbot import db, llm
from psxbot.config import Config

log = logging.getLogger(__name__)

SCOPE_W = {"company": 1.0, "sector": 0.5, "market": 0.25}
HALF_LIFE = 3

# FR-NEWS-03 built-in finance word lists.
# shortcut: no negation handling ("not profitable" counts positive); LLM scoring covers it.
POS = set("""
profit profits gain gains surge surges surged rise rises rose rising rally rallies rallied jump
jumps jumped soar soars soared record high higher growth grow grows grew strong stronger boost
boosts boosted upgrade upgraded beat beats exceeds dividend payout bonus expansion expand
recovery recover recovers recovered positive optimism optimistic bullish up upbeat improve
improves improved improvement approve approved approval inflows inflow cut cuts eased easing
relief deal agreement win wins won launch launches outperform buyback stable stability
""".split())
NEG = set("""
loss losses fall falls fell falling drop drops dropped decline declines declined plunge plunges
plunged slump slumps slumped crash crashes crashed low lower weak weaker weakness downgrade
downgraded miss misses missed default defaults debt deficit negative pessimism bearish down
slowdown shortage shortages hike hikes hiked inflation outflows outflow penalty fine fined
probe lawsuit fraud strike strikes protest protests shutdown halt halted suspend suspended
crisis risk risks concern concerns pressure tumble tumbles tumbled sell-off selloff volatile
""".split())


def keyword_score(title: str) -> float:
    """(pos - neg) / (pos + neg) over known words; 0 when none."""
    words = re.findall(r"[a-z]+(?:-[a-z]+)?", title.lower())
    pos = sum(w in POS for w in words)
    neg = sum(w in NEG for w in words)
    return 0.0 if pos + neg == 0 else (pos - neg) / (pos + neg)


def recency_weight(age_days: float) -> float:
    """FR-NEWS-05: half-life 3 days."""
    return 0.5 ** (max(age_days, 0) / HALF_LIFE)


def score_unscored(con: sqlite3.Connection, choice: str, cfg: Config, today: dt.date,
                   client: Any = None) -> int:
    """Score window headlines not yet scored by `choice`; cache score + news_model per row.

    Each unique title is scored once (fanned-out rows share it). An LLM failure falls back to
    keywords for the rest of the run; those rows retry the LLM next run.
    """
    start = (today - dt.timedelta(days=cfg.news.get("lookback_days", 7))).isoformat()
    titles = [r[0] for r in con.execute(
        "SELECT DISTINCT title FROM headlines WHERE published_at >= ? "
        "AND (score IS NULL OR news_model IS NOT ?)", (start, choice))]
    use_llm = choice != llm.KEYWORDS
    for i in range(0, len(titles), llm.BATCH):
        batch = titles[i:i + llm.BATCH]
        scores = llm.score_batch(batch, choice, con, cfg, today, client) if use_llm else None
        label = choice
        if scores is None:
            use_llm = False
            scores, label = [keyword_score(t) for t in batch], llm.KEYWORDS
        with con:
            con.executemany("UPDATE headlines SET score = ?, news_model = ? "
                            "WHERE title = ? AND published_at >= ?",
                            [(s, label, t, start) for s, t in zip(scores, batch, strict=True)])
    return len(titles)


def stock_score(con: sqlite3.Connection, symbol: str, today: dt.date,
                lookback_days: int = 7) -> tuple[float | None, list[dict]]:
    """FR-NEWS-05/06: weighted News Score and top 3 headlines by |score| x weight."""
    start = (today - dt.timedelta(days=lookback_days)).isoformat()
    df = db.read_df(con, "SELECT title, source, link, published_at, scope, score, news_model "
                         "FROM headlines WHERE symbol = ? AND published_at >= ? "
                         "AND score IS NOT NULL ORDER BY published_at DESC",
                    (symbol, start)).drop_duplicates("title")
    if df.empty:
        return None, []
    age = (pd.Timestamp(today) - pd.to_datetime(df.published_at).dt.normalize()).dt.days
    df["weight"] = [recency_weight(a) * SCOPE_W.get(s, 0) for a, s in zip(age, df.scope,
                                                                             strict=True)]
    if df.weight.sum() == 0:
        return None, []
    score = float((df.score * df.weight).sum() / df.weight.sum())
    df["impact"] = df.score.abs() * df.weight
    top = df.nlargest(3, "impact")[["title", "source", "published_at", "scope", "score",
                                    "news_model"]]
    return score, top.to_dict("records")
