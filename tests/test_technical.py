"""Tests for indicators and technical scores. FR-TECH-01..04, NFR-05."""

import numpy as np
import pandas as pd
import pytest

from psxbot.synthetic import make_ohlcv
from psxbot.technical import indicators, pressure, rma, score, score_series


def _frame(close):
    close = pd.Series(close, dtype=float, index=pd.bdate_range("2026-01-01", periods=len(close)))
    return pd.DataFrame({"open": close, "high": close + 1, "low": close - 1, "close": close,
                         "volume": 1000.0})


def _ref_rsi(close, n=14):
    """Independent loop implementation of Wilder RSI."""
    d = np.diff(close)
    g, lo = np.clip(d, 0, None), np.clip(-d, 0, None)
    ag, al = g[:n].mean(), lo[:n].mean()
    out = [np.nan] * n + [100 - 100 / (1 + ag / al)]
    for i in range(n, len(d)):
        ag = (ag * (n - 1) + g[i]) / n
        al = (al * (n - 1) + lo[i]) / n
        out.append(100 - 100 / (1 + ag / al))
    return np.array(out)


def test_fr_tech_01_sma_ema_hand_computed():
    ind = indicators(_frame(range(1, 61)))
    assert ind["sma20"].iloc[19] == pytest.approx(10.5)
    assert ind["sma50"].iloc[59] == pytest.approx(35.5)
    assert np.isnan(ind["sma20"].iloc[18])
    # EMA12 recursion by hand on first 3 values: k = 2/13
    k = 2 / 13
    e = 1.0
    for x in (2.0, 3.0):
        e = x * k + e * (1 - k)
    assert ind["ema12"].iloc[2] == pytest.approx(e)


def test_fr_tech_01_rsi_matches_reference_and_bounded():
    df = make_ohlcv("LUCK", 300, end=pd.Timestamp("2026-12-04").date())
    ind = indicators(df)
    np.testing.assert_allclose(ind["rsi14"].to_numpy(), _ref_rsi(df.close.to_numpy()),
                               rtol=1e-9, equal_nan=True)
    r = ind["rsi14"].dropna()
    assert ((r >= 0) & (r <= 100)).all()
    assert indicators(_frame(range(1, 40)))["rsi14"].iloc[-1] == 100.0  # only gains


def test_fr_tech_01_atr_bollinger_volume_52w():
    ind = indicators(_frame([10.0] * 30))
    assert ind["atr14"].iloc[-1] == pytest.approx(2.0)  # high-low = 2, no gaps
    assert ind["bb_upper"].iloc[-1] == pytest.approx(10.0)  # zero std
    assert ind["vol_ratio"].iloc[-1] == pytest.approx(1.0)
    assert ind["dist_52w_high"].iloc[-1] == pytest.approx(0.0)


def test_rma_seed_is_sma():
    s = pd.Series([1.0, 2, 3, 4, 5])
    out = rma(s, 3)
    assert out.iloc[2] == pytest.approx(2.0)
    assert out.iloc[3] == pytest.approx((2.0 * 2 + 4) / 3)


def test_nfr05_no_look_ahead():
    df = make_ohlcv("OGDC", 400, end=pd.Timestamp("2026-12-04").date())
    short, full = indicators(df.iloc[:300]), indicators(df)
    pd.testing.assert_frame_equal(short, full.iloc[:300])
    pd.testing.assert_series_equal(score_series(short), score_series(full).iloc[:300])
    pd.testing.assert_series_equal(score_series(short, "long"),
                                   score_series(full, "long").iloc[:300])


def test_fr_tech_02_03_scores_bounded_and_directional():
    # Swings keep RSI out of the extremes; a straight fall reads oversold (+1) by design.
    wiggle = 4 * np.sin(np.arange(300) / 2)
    up = _frame(np.linspace(100, 200, 300) + wiggle)
    down = _frame(np.linspace(200, 100, 300) + wiggle)
    for h in ("short", "long"):
        s_up = score_series(indicators(up), h).iloc[-100:]
        s_down = score_series(indicators(down), h).iloc[-100:]
        assert s_down.mean() < 0 < s_up.mean()  # short score is noisy day to day
        assert s_up.between(-1, 1).all() and s_down.between(-1, 1).all()
    assert score(up, "long")[0] > 0 > score(down, "long")[0]


def test_fr_tech_04_reasons_for_every_part():
    df = make_ohlcv("MEBL", 300, end=pd.Timestamp("2026-12-04").date())
    _, short = score(df, "short")
    _, long = score(df, "long")
    assert len(short) == 4 and any("RSI14" in r for r in short)
    assert len(long) == 4 and any("200-day" in r for r in long)


def test_score_none_without_history():
    s, reasons = score(_frame([10.0]), "long")
    assert s is None and reasons == []


def test_fr_tech_05_pressure_estimate():
    idx = pd.bdate_range("2026-01-01", periods=30)
    up = pd.DataFrame({"open": 10.0, "high": 12.0, "low": 10.0, "close": 12.0, "volume": 100.0},
                      index=idx)
    p = pressure(up)
    assert p["days"] == 20 and p["buy_pct"] == 1 and p["sell_volume"] == 0
    flat = up.assign(high=10.0, close=10.0)  # high == low: half each, no divide by zero
    assert pressure(flat)["buy_pct"] == 0.5
    mixed = up.copy()
    mixed.iloc[-1, mixed.columns.get_loc("close")] = 10.5  # last bar closes a quarter up
    m = pressure(mixed)
    assert m["last"]["buy_pct"] == pytest.approx(0.25)
    assert m["buy_pct"] + m["sell_pct"] == pytest.approx(1)
    assert pressure(mixed.iloc[:-1]) == p  # NFR-05: a later bar never changes earlier output
    assert pressure(up.iloc[:0]) is None
