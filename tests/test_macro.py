"""Tests for the Economic Score. FR-MACRO-01..04."""

import datetime as dt
import logging
import math
from pathlib import Path

import pandas as pd
import pytest

from psxbot import db, macro
from psxbot.config import load_config

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.date(2026, 12, 6)


@pytest.fixture
def cfg():
    c = load_config(ROOT / "config.yaml", ROOT / "none.yaml")
    c.macro["sbp_rate_trend"] = 0
    return c


def series(change):
    return pd.Series([100.0] * 21 + [100.0 * (1 + change)])


def test_fr_macro_01_20day_change_and_store(cfg, tmp_path):
    con = db.connect(tmp_path / "t.db")
    chg = macro.changes(cfg, con, TODAY, history=lambda t: series(0.05))
    assert chg == {k: pytest.approx(0.05) for k in cfg.macro["tickers"]}
    assert con.execute("SELECT COUNT(*) FROM macro_inputs").fetchone()[0] == 5


def test_fr_macro_04_download_failure_scores_zero(cfg, caplog):
    def boom(t):
        raise ConnectionError("offline")

    with caplog.at_level(logging.WARNING):
        chg = macro.changes(cfg, history=boom)
    assert set(chg.values()) == {None}
    assert "download failed" in caplog.text
    assert macro.scores(chg, cfg)["market"] == 0


def test_fr_macro_03_market_and_sector(cfg):
    chg = {"brent": 0.05, "usdpkr": 0.0, "spx": 0.0, "gold": 0.0, "dxy": 0.0}
    sc = macro.scores(chg, cfg)
    t = math.tanh(1)
    assert sc["market"] == pytest.approx(-t / 5)  # oil up hurts the market
    assert sc["exploration"] == pytest.approx(t / 5)  # but helps E&P
    assert macro.stock_score(sc, cfg, "OGDC") == sc["exploration"]
    assert macro.stock_score(sc, cfg, "UNKNOWN") == sc["market"]


def test_fr_macro_02_rate_trend(cfg):
    chg = dict.fromkeys(cfg.macro["tickers"], 0.0)
    cfg.macro["sbp_rate_trend"] = -1  # cutting
    sc = macro.scores(chg, cfg)
    assert sc["market"] == pytest.approx(0.3)
    assert sc["banks"] == pytest.approx(-0.15)  # cuts squeeze bank margins
    cfg.macro["sbp_rate_trend"] = 1
    assert macro.scores(chg, cfg)["market"] == pytest.approx(-0.3)


def test_scores_clipped(cfg):
    cfg.macro["sbp_rate_trend"] = -1
    chg = {"brent": -1, "usdpkr": -1, "spx": 1, "gold": -1, "dxy": -1}
    assert macro.scores(chg, cfg)["market"] == 1.0


def test_stale_manual_inputs(cfg):
    cfg.macro["last_updated"] = dt.date(2026, 10, 1)
    assert macro.stale(cfg, TODAY) is True
    cfg.macro["last_updated"] = dt.date(2026, 12, 1)
    assert macro.stale(cfg, TODAY) is False
