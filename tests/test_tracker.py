"""Tests for the signal log + realised returns. FR-EVAL-03, FR-EVAL-04."""

import datetime as dt
from pathlib import Path

import pytest

from psxbot import db, prices, tracker
from psxbot.config import load_config
from psxbot.signals import Signal
from psxbot.synthetic import make_ohlcv

ROOT = Path(__file__).resolve().parent.parent
CFG = load_config(ROOT / "config.yaml", ROOT / "none.yaml")


def test_fr_eval_03_04_log_fill_and_stats(tmp_path):
    con = db.connect(tmp_path / "t.db")
    df = make_ohlcv("MEBL", 60, end=dt.date(2026, 12, 4))
    prices._store(con, "MEBL", df, "synthetic", dt.date(2026, 12, 4))
    day = df.index[30].date()
    sigs = [Signal("MEBL", "short", "BUY", 0.5, "High", 1.0, 0.9, 1.2, 10),
            Signal("MEBL", "long", "SELL", -0.4, "Medium", 1.0)]
    assert tracker.log(con, sigs, day, "ml_x", "keywords") == 2
    tracker.log(con, sigs, day, "ml_x", "keywords")  # same-day rerun replaces, not duplicates
    assert con.execute("SELECT COUNT(*) FROM signals").fetchone()[0] == 2
    assert tracker.fill_returns(con, CFG) == 4  # 2 rows x (5d, 20d)
    ret5 = con.execute("SELECT ret_5d FROM signals WHERE horizon='short'").fetchone()[0]
    assert ret5 == pytest.approx(df.close.iloc[35] / df.close.iloc[30] - 1)
    st = tracker.stats(con).set_index("horizon")
    assert st.loc["short", "signals"] == 1
    assert st.loc["short", "hit_rate"] == float(ret5 > 0)


def test_returns_wait_for_future_bars(tmp_path):
    con = db.connect(tmp_path / "t.db")
    df = make_ohlcv("MEBL", 30, end=dt.date(2026, 12, 4))
    prices._store(con, "MEBL", df, "synthetic", dt.date(2026, 12, 4))
    tracker.log(con, [Signal("MEBL", "short", "BUY", 0.5, "High", 1.0)],
                df.index[-3].date(), None, None)
    assert tracker.fill_returns(con, CFG) == 0


def test_fr_eval_04_evaluate_after_costs_vs_benchmark(tmp_path):
    import pandas as pd

    con = db.connect(tmp_path / "t.db")
    df = make_ohlcv("MEBL", 60, end=dt.date(2026, 12, 4))
    prices._store(con, "MEBL", df, "synthetic", dt.date(2026, 12, 4))
    idx = pd.DataFrame({"index_name": "KSE100", "date": df.index.date.astype(str),
                        "close": 1000.0, "fetched_at": "2026-12-04"})  # flat benchmark
    db.upsert_df(con, "index_prices", idx, ["index_name", "date"])
    day = df.index[30].date()
    tracker.log(con, [Signal("MEBL", "short", "BUY", 0.5, "High", 100.0)], day, None, None)
    ev = tracker.evaluate(con, CFG).set_index(["horizon", "action"])
    r = ev.loc[("short", "BUY")]
    raw = df.close.iloc[35] / df.close.iloc[30] - 1
    assert r.signals == 1 and r.avg_return == pytest.approx(raw)
    assert r.after_costs < r.avg_return  # round-trip costs taken off
    assert r.benchmark == 0 and r.excess == pytest.approx(r.after_costs)
    assert ev.loc[("long", "SELL")].signals == 0


def test_log_stores_reasons_and_shares_and_evaluate_can_be_read_only(tmp_path):
    con = db.connect(tmp_path / "t.db")
    df = make_ohlcv("MEBL", 60, end=dt.date(2026, 12, 4))
    prices._store(con, "MEBL", df, "synthetic", dt.date(2026, 12, 4))
    tracker.log(con, [Signal("MEBL", "short", "BUY", 0.5, "High", 1.0, 0.9, 1.2, 10,
                             reasons=["a", "b"])], df.index[30].date(), None, None)
    assert con.execute("SELECT reasons, shares FROM signals").fetchone() == ('["a", "b"]', 10)
    tracker.evaluate(con, CFG, fill=False)
    assert con.execute("SELECT ret_5d FROM signals").fetchone()[0] is None
