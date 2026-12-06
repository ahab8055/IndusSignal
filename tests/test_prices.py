"""Tests for prices + corporate-action adjustment. FR-DATA-01..04, FR-DATA-06, NFR-02, NFR-03."""

import datetime as dt
import logging

import pandas as pd
import pytest

from psxbot import db, prices
from psxbot.config import CorporateAction

TODAY = dt.date(2026, 12, 4)


@pytest.fixture
def con(tmp_path):
    c = db.connect(tmp_path / "t.db")
    yield c
    c.close()


def _raw(n=5, close=110.0, start="2026-11-27"):
    dates = pd.bdate_range(start, periods=n)
    return pd.DataFrame({"date": dates, "open": close, "high": close + 1, "low": close - 1,
                         "close": close, "volume": 1000.0, "is_anomaly": False})


class FakePsx:
    def __init__(self, frames=None, fail=()):
        self.frames, self.fail, self.calls, self.starts = frames or {}, set(fail), [], []

    def __call__(self, symbol, start=None, end=None, cache=True):
        self.calls.append(symbol)
        self.starts.append(start)
        if symbol in self.fail:
            raise ConnectionError("down")
        return self.frames.get(symbol, _raw())


@pytest.fixture
def fake(monkeypatch):
    f = FakePsx()
    monkeypatch.setattr(prices.psxdata, "stocks", f)
    return f


def test_fr_data_03_drops_anomalies_dupes_and_sorts():
    df = pd.DataFrame({
        "date": ["2026-01-03", "2026-01-01", "2026-01-02", "2026-01-02"],
        "open": [3, 1, 2, 2.5], "high": [3, 1, 2, 2.5], "low": [3, 1, 2, 2.5],
        "close": [3, 1, 2, 2.5], "volume": [1, 1, 1, 1],
        "is_anomaly": [True, False, False, False],
    })
    out = prices.clean(df, "t")
    assert out.index.tolist() == [pd.Timestamp("2026-01-01"), pd.Timestamp("2026-01-02")]
    assert out.loc["2026-01-02", "close"] == 2.5  # last duplicate kept


def test_nfr03_unexpected_columns_raise_clear_error():
    with pytest.raises(prices.DataSourceError, match="missing columns.*close"):
        prices.clean(pd.DataFrame({"date": [], "open": [], "high": [], "low": [],
                                   "Close_Price": [], "volume": []}), "psxdata X")


def test_fr_data_02_csv_beats_download(con, fake, tmp_path):
    csv_dir = tmp_path / "csv"
    csv_dir.mkdir()
    _raw(close=50.0).to_csv(csv_dir / "LUCK.csv", index=False)
    df = prices.fetch_raw(con, "LUCK", 30, TODAY, csv_dir)
    assert fake.calls == []
    assert (df.close == 50.0).all()


def test_fr_data_01_04_download_stored_and_same_day_rerun_cached(con, fake, tmp_path):
    a = prices.fetch_raw(con, "LUCK", 30, TODAY, tmp_path)
    b = prices.fetch_raw(con, "LUCK", 30, TODAY, tmp_path)
    assert fake.calls == ["LUCK"]
    pd.testing.assert_frame_equal(a, b, check_freq=False)
    prices.fetch_raw(con, "LUCK", 30, TODAY + dt.timedelta(days=1), tmp_path)
    assert fake.calls == ["LUCK", "LUCK"]  # next day re-downloads


def test_nfr01_next_day_fetches_only_recent_bars(con, fake, tmp_path):
    fake.frames["LUCK"] = _raw(n=30, start="2026-10-26")
    prices.fetch_raw(con, "LUCK", 40, TODAY, tmp_path)
    assert fake.starts[0] == TODAY - dt.timedelta(days=40)  # first time: full window
    fake.frames["LUCK"] = _raw(n=6, close=120.0, start="2026-11-30")  # incl. new bar 12-07
    df = prices.fetch_raw(con, "LUCK", 40, dt.date(2026, 12, 7), tmp_path)
    assert fake.starts[1] == dt.date(2026, 12, 4) - dt.timedelta(days=prices.OVERLAP_DAYS)
    assert df.index.min() == pd.Timestamp("2026-10-28")  # old history read from DB
    assert df.index.max() == pd.Timestamp("2026-12-07") and df.close.iloc[-1] == 120.0


def _bonus():
    return CorporateAction(symbol="LUCK", ex_date=dt.date(2026, 12, 1), type="bonus", ratio=0.10)


def test_corporate_bonus_10pct_worked_example():
    raw = prices.clean(_raw(), "t")  # 2026-11-27 .. 2026-12-03, all close 110
    adj = prices.adjust(raw, [_bonus()])
    pre = adj.index < pd.Timestamp("2026-12-01")
    assert adj.loc[pre, "close"].tolist() == pytest.approx([100.0, 100.0])
    assert adj.loc[pre, "volume"].tolist() == pytest.approx([1100.0, 1100.0])
    assert (adj.loc[~pre, "close"] == 110.0).all()
    assert (raw.close == 110.0).all()  # raw untouched


def test_corporate_no_double_adjust(con, fake, tmp_path):
    fake.frames["LUCK"] = _raw()
    a = prices.get_prices(con, "LUCK", 30, [_bonus()], TODAY, tmp_path)
    b = prices.get_prices(con, "LUCK", 30, [_bonus()], TODAY, tmp_path)
    pd.testing.assert_frame_equal(a, b, check_freq=False)
    stored = db.read_df(con, "SELECT close FROM prices WHERE symbol='LUCK'")
    assert (stored.close == 110.0).all()  # DB keeps raw


def test_corporate_split_and_dividend():
    raw = prices.clean(_raw(close=100.0), "t")
    ex = dt.date(2026, 12, 1)
    split = prices.adjust(raw, [CorporateAction(symbol="X", ex_date=ex, type="split", ratio=2)])
    assert split.close.iloc[0] == 50.0 and split.volume.iloc[0] == 2000.0
    div = prices.adjust(raw, [CorporateAction(symbol="X", ex_date=ex, type="dividend",
                                              amount=10)])
    assert div.close.iloc[0] == pytest.approx(90.0) and div.volume.iloc[0] == 1000.0


def test_gap_over_15pct_warns_unless_action_entered(caplog):
    df = _raw()
    df.loc[2:, ["open", "high", "low", "close"]] = 80.0  # ~27% drop on 2026-12-01
    raw = prices.clean(df, "t")
    with caplog.at_level(logging.WARNING):
        assert prices.gap_warnings("LUCK", raw, []) == [dt.date(2026, 12, 1)]
    assert "unexplained gap" in caplog.text
    assert prices.gap_warnings("LUCK", raw, [_bonus()]) == []


def test_nfr02_one_stock_fails_others_continue(con, fake, tmp_path):
    fake.fail = {"OGDC"}
    out, failures = prices.get_watchlist_prices(con, ["LUCK", "OGDC", "MEBL"], 30, [_bonus()],
                                                TODAY, tmp_path)
    assert set(out) == {"LUCK", "MEBL"}
    assert "OGDC" in failures
    assert len(db.read_df(con, "SELECT * FROM corporate_actions")) == 1


def test_nfr03_format_change_stops_run(con, fake, tmp_path):
    fake.frames["LUCK"] = _raw().rename(columns={"close": "Close"})
    with pytest.raises(prices.DataSourceError):
        prices.get_watchlist_prices(con, ["LUCK", "MEBL"], 30, [], TODAY, tmp_path)


def test_fr_data_06_index_from_psxdata(con, fake, tmp_path):
    s = prices.get_index(con, "KSE100", 30, TODAY, tmp_path)
    assert len(s) == 5
    assert len(db.read_df(con, "SELECT * FROM index_prices")) == 5


def test_fr_data_06_index_csv_fallback(con, fake, tmp_path):
    fake.fail = {"KSE100"}
    pd.DataFrame({"date": ["2026-12-01", "2026-12-02"], "close": [1.0, 2.0]}).to_csv(
        tmp_path / "KSE100.csv", index=False)
    s = prices.get_index(con, "KSE100", 30, TODAY, tmp_path)
    assert s.tolist() == [1.0, 2.0]


def test_fr_data_06_index_no_source_raises(con, fake, tmp_path):
    fake.fail = {"KSE100"}
    with pytest.raises(ValueError, match="no .*KSE100.csv"):
        prices.get_index(con, "KSE100", 30, TODAY, tmp_path)
