"""Tests for the backtest. FR-EVAL-01/02, NFR-05."""

from pathlib import Path

import pandas as pd
import pytest

from psxbot import backtest, db
from psxbot.config import load_config
from psxbot.costs import side_cost
from psxbot.synthetic import make_ohlcv

ROOT = Path(__file__).resolve().parent.parent
CFG = load_config(ROOT / "config.yaml", ROOT / "none.yaml")


def _flat(n=30, price=100.0):
    idx = pd.bdate_range("2026-01-01", periods=n)
    return pd.DataFrame({"open": price, "high": price, "low": price, "close": price,
                         "volume": 1000.0}, index=idx)


def _flags(n, *days):
    s = pd.Series(False, index=range(n))
    s.iloc[list(days)] = True
    return s.set_axis(pd.bdate_range("2026-01-01", periods=n))


def test_fr_eval_01_flat_series_loses_exactly_the_costs():
    df = _flat()
    trades, eq = backtest.simulate(df, _flags(30, 5), _flags(30, 10),
                                   pd.Series(1.0, index=df.index), CFG.costs, 1_000_000)
    n = trades.shares.iloc[0]
    expected = 1_000_000 - 2 * side_cost(100, n, CFG.costs)
    assert eq.iloc[-1] == pytest.approx(expected)
    assert trades.pnl.iloc[0] == pytest.approx(expected - 1_000_000)


def test_nfr05_no_same_bar_fill():
    df = _flat()
    df["open"] = df["high"] = df["low"] = df["close"] = range(100, 130)
    far = pd.Series(100.0, index=df.index)  # wide ATR: stop/target never hit
    trades, _ = backtest.simulate(df, _flags(30, 5), _flags(30, 10), far, CFG.costs, 1_000_000)
    t = trades.iloc[0]
    assert t.entry_date == df.index[6] and t.entry == 106  # signal day 5 -> day 6 open
    assert t.exit_date == df.index[11] and t.reason == "sell signal"


def test_stop_and_target_with_gap():
    df = _flat()
    df.loc[df.index[8], ["open", "low"]] = [90.0, 89.0]  # gaps below stop 98
    trades, _ = backtest.simulate(df, _flags(30, 5), _flags(30), pd.Series(1.0, index=df.index),
                                  CFG.costs, 1_000_000)
    assert trades.reason.iloc[0] == "stop" and trades.exit.iloc[0] == 90.0  # filled at gap open
    df = _flat()
    df.loc[df.index[8], "high"] = 105.0  # target = 100 + 2*2 = 104
    trades, _ = backtest.simulate(df, _flags(30, 5), _flags(30), pd.Series(1.0, index=df.index),
                                  CFG.costs, 1_000_000)
    assert trades.reason.iloc[0] == "target" and trades.exit.iloc[0] == 104.0


def test_fr_eval_02_run_reports_stats_next_to_buy_and_hold(tmp_path):
    df = make_ohlcv("LUCK", 500, end=pd.Timestamp("2026-12-04").date())
    res = backtest.run(df, CFG)
    for k in ("total_return", "cagr", "max_drawdown", "win_rate", "trades", "total_costs"):
        assert k in res["stats"]
    assert set(res["buy_and_hold"]) == {"total_return", "cagr", "max_drawdown"}
    assert res["stats"]["max_drawdown"] <= 0
    con = db.connect(tmp_path / "t.db")
    backtest.save_run(con, "LUCK", res, CFG)
    row = db.read_df(con, "SELECT * FROM backtest_runs")
    assert len(row) == 1 and "buy_and_hold" in row.stats.iloc[0]
