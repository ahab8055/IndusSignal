"""Tests for headline scoring + News Score. FR-NEWS-03..06."""

import datetime as dt
from pathlib import Path

import pandas as pd
import pytest

from psxbot import db, sentiment
from psxbot.config import load_config

ROOT = Path(__file__).resolve().parent.parent
CFG = load_config(ROOT / "config.yaml", ROOT / "none.yaml")
TODAY = dt.date(2026, 12, 6)


def test_fr_news_03_keyword_score():
    assert sentiment.keyword_score("Profit surges to record") == 1
    assert sentiment.keyword_score("Shares plunge on loss") == -1
    assert sentiment.keyword_score("Profit falls") == 0
    assert sentiment.keyword_score("Board meeting on Monday") == 0


@pytest.mark.parametrize("age,w", [(0, 1.0), (3, 0.5), (6, 0.25)])
def test_fr_news_05_recency_weight(age, w):
    assert sentiment.recency_weight(age) == pytest.approx(w)


def _put(con, rows):
    db.upsert_df(con, "headlines", pd.DataFrame(rows).assign(fetched_at="2026-12-06"),
                 ["link", "symbol"])


def test_fr_news_05_06_stock_score_and_top3(tmp_path):
    con = db.connect(tmp_path / "t.db")
    _put(con, [
        {"title": "A", "link": "1", "symbol": "LUCK", "scope": "company",
         "published_at": "2026-12-06T09:00:00", "score": 1.0, "news_model": "keywords",
         "source": "s"},
        {"title": "B", "link": "2", "symbol": "LUCK", "scope": "market",
         "published_at": "2026-12-03T09:00:00", "score": -1.0, "news_model": "keywords",
         "source": "s"},
        {"title": "C", "link": "3", "symbol": "LUCK", "scope": "sector",
         "published_at": "2026-12-06T09:00:00", "score": 0.0, "news_model": "keywords",
         "source": "s"},
        {"title": "Old", "link": "4", "symbol": "LUCK", "scope": "company",
         "published_at": "2026-11-01T09:00:00", "score": -1.0, "news_model": "keywords",
         "source": "s"},
    ])
    score, top = sentiment.stock_score(con, "LUCK", TODAY, 7)
    # weights: A 1, B 0.25*0.5=0.125, C 0.5; old one ignored (outside lookback)
    assert score == pytest.approx((1 - 0.125) / (1 + 0.125 + 0.5))
    assert [h["title"] for h in top] == ["A", "B", "C"]
    assert sentiment.stock_score(con, "MEBL", TODAY, 7) == (None, [])


def test_fr_news_04_scores_unique_titles_once_with_keywords(tmp_path):
    con = db.connect(tmp_path / "t.db")
    base = {"title": "Lucky Cement profit jumps", "scope": "company",
            "published_at": "2026-12-05T09:00:00", "source": "s"}
    _put(con, [base | {"link": "1", "symbol": "LUCK"}, base | {"link": "2", "symbol": "LUCK"}])
    assert sentiment.score_unscored(con, "keywords", CFG, TODAY) == 1
    assert con.execute("SELECT DISTINCT score, news_model FROM headlines").fetchall() == [
        (1.0, "keywords")]
    assert sentiment.score_unscored(con, "keywords", CFG, TODAY) == 0  # cached


def test_fr_news_04_llm_failure_falls_back_to_keywords(tmp_path, monkeypatch):
    con = db.connect(tmp_path / "t.db")
    _put(con, [{"title": "Profit surges", "link": "1", "symbol": "LUCK", "scope": "company",
                "published_at": "2026-12-05T09:00:00", "source": "s"}])
    monkeypatch.setattr(sentiment.llm, "score_batch", lambda *a, **k: None)
    sentiment.score_unscored(con, "ollama/qwen3:8b", CFG, TODAY)
    assert con.execute("SELECT score, news_model FROM headlines").fetchone() == (1.0, "keywords")
