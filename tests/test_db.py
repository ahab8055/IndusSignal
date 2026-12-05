"""Tests for SQLite storage. FR-DATA-04, FR-EVAL-03."""

import datetime as dt

import pandas as pd
import pytest

from psxbot import db


@pytest.fixture
def con(tmp_path):
    c = db.connect(tmp_path / "t.db")
    yield c
    c.close()


def _rows(close=10.0):
    return pd.DataFrame({"symbol": ["LUCK", "LUCK"], "date": ["2026-01-01", "2026-01-02"],
                         "open": close, "high": close, "low": close,
                         "close": [close, close + 1], "volume": 100.0, "source": "test",
                         "fetched_at": "2026-01-02"})


def test_fresh_db_gets_schema(con):
    assert con.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION
    assert {"prices", "index_prices", "corporate_actions", "headlines", "signals",
            "user_trades", "llm_spend", "backtest_runs", "fundamentals_snapshots",
            "macro_inputs"} <= set(db.tables(con))
    assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_reconnect_keeps_data(tmp_path):
    c = db.connect(tmp_path / "t.db")
    db.upsert_df(c, "prices", _rows(), ["symbol", "date"])
    c.close()
    c = db.connect(tmp_path / "t.db")
    assert len(db.read_df(c, "SELECT * FROM prices")) == 2


def test_fr_data_04_upsert_idempotent(con):
    db.upsert_df(con, "prices", _rows(10), ["symbol", "date"])
    db.upsert_df(con, "prices", _rows(10), ["symbol", "date"])
    db.upsert_df(con, "prices", _rows(20), ["symbol", "date"])
    df = db.read_df(con, "SELECT * FROM prices ORDER BY date")
    assert len(df) == 2
    assert df.close.tolist() == [20, 21]


def test_upsert_rejects_unknown_table_and_column(con):
    with pytest.raises(ValueError):
        db.upsert_df(con, "prices; DROP TABLE prices", _rows(), ["symbol", "date"])
    with pytest.raises(ValueError):
        db.upsert_df(con, "prices", _rows().assign(evil=1), ["symbol", "date"])


def test_backup_prunes_to_keep(con, tmp_path):
    out = tmp_path / "backups"
    start = dt.date(2026, 1, 1)
    for i in range(35):
        db.backup(con, out, keep=30, today=start + dt.timedelta(days=i))
    files = sorted(out.glob("psxbot_*.db"))
    assert len(files) == 30
    assert files[0].name == "psxbot_2026-01-06.db"


def test_fr_eval_03_export_round_trips(con, tmp_path):
    db.upsert_df(con, "prices", _rows(), ["symbol", "date"])
    path = db.export(con, "prices", tmp_path / "out" / "prices.csv")
    back = pd.read_csv(path)
    orig = db.read_df(con, "SELECT * FROM prices")
    pd.testing.assert_frame_equal(back, orig, check_dtype=False)


def test_export_unknown_table(con, tmp_path):
    with pytest.raises(ValueError, match="Unknown table"):
        db.export(con, "nope", tmp_path / "x.csv")
