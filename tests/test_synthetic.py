"""Tests for synthetic data. FR-DATA-05."""

import datetime as dt

import pandas as pd

from psxbot.synthetic import make_ohlcv


def test_fr_data_05_deterministic_and_valid():
    end = dt.date(2026, 12, 4)
    a = make_ohlcv("LUCK", 300, end=end)
    pd.testing.assert_frame_equal(a, make_ohlcv("LUCK", 300, end=end))
    assert not a.equals(make_ohlcv("OGDC", 300, end=end))
    assert len(a) == 300 and a.index.is_monotonic_increasing
    assert (a.low <= a[["open", "close"]].min(axis=1)).all()
    assert (a.high >= a[["open", "close"]].max(axis=1)).all()
    assert (a.volume > 0).all()
