"""Tests for the fundamentals factor. FR-FUND-01..03."""

import datetime as dt
import math
from pathlib import Path

import pandas as pd
import pytest

from psxbot import db
from psxbot import fundamentals as fu
from psxbot.config import load_config

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.date(2026, 12, 6)

SCR = pd.DataFrame({
    "symbol": ["LUCK", "P1", "P2", "P3", "LOSS", "SOLO"],
    "sector": [804, 804, 804, 804, 804, 999],
    "pe_ratio": [5.0, 10.0, 10.0, 10.0, -3.0, 8.0],
    "dividend_yield": [6.0, 3.0, 3.0, 3.0, None, 2.0],
})


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml", ROOT / "none.yaml")


def test_fr_fund_03_score_vs_sector_median(cfg):
    m, src = fu.metrics(SCR, cfg, "LUCK")
    assert src == "screener" and m == {"pe": 5.0, "dividend_yield": 6.0}
    # median PE of positive values in sector: [5,10,10,10] -> 10 ; yield [6,3,3,3] -> 3
    assert fu.score(m, SCR, "LUCK") == pytest.approx((math.tanh(0.5) + math.tanh(1)) / 2)


def test_negative_pe_skipped(cfg):
    m, _ = fu.metrics(SCR, cfg, "LOSS")
    assert fu.score(m, SCR, "LOSS") is None  # loss-maker, no yield -> nothing to score


def test_too_few_peers_or_unknown_symbol_none(cfg):
    assert fu.score(fu.metrics(SCR, cfg, "SOLO")[0], SCR, "SOLO") is None
    assert fu.score({}, SCR, "NOPE") is None


def test_fr_fund_02_override_wins(cfg):
    cfg.fundamentals_overrides = {"LUCK": {"pe": 20.0}}
    m, src = fu.metrics(SCR, cfg, "LUCK")
    assert m["pe"] == 20.0 and m["dividend_yield"] == 6.0 and src == "override"


def test_fr_fund_01_screener_failure_drops_factor(cfg, monkeypatch, tmp_path):
    def boom():
        raise ConnectionError("offline")

    monkeypatch.setattr(fu.psxdata, "screener", boom)
    con = db.connect(tmp_path / "t.db")
    assert fu.scores(con, cfg, ["LUCK"], TODAY) == {"LUCK": None}


def test_snapshot_archived(cfg, tmp_path):
    con = db.connect(tmp_path / "t.db")
    fu.scores(con, cfg, ["LUCK", "P1"], TODAY, scr=SCR)
    assert con.execute("SELECT COUNT(*) FROM fundamentals_snapshots").fetchone()[0] == 2
