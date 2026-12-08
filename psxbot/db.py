"""SQLite storage: connect, read/upsert helpers, backup, export. FR-DATA-04, FR-EVAL-03."""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

import pandas as pd

SCHEMA = Path(__file__).resolve().parent.parent / "schema.sql"
SCHEMA_VERSION = 2


def connect(path: str | Path = "data/psxbot.db") -> sqlite3.Connection:
    """Open DB (WAL, foreign keys); apply schema.sql when user_version is behind."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    if con.execute("PRAGMA user_version").fetchone()[0] < SCHEMA_VERSION:
        con.executescript(SCHEMA.read_text())
        # v1 -> v2: CREATE IF NOT EXISTS won't add columns to an existing table.
        have = {r[1] for r in con.execute("PRAGMA table_info(signals)")}
        for col, typ in (("reasons", "TEXT"), ("shares", "INTEGER")):
            if col not in have:
                con.execute(f"ALTER TABLE signals ADD COLUMN {col} {typ}")
        con.commit()
    return con


def tables(con: sqlite3.Connection) -> list[str]:
    rows = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return [r[0] for r in rows]


def _check_table(con: sqlite3.Connection, table: str) -> None:
    # Table names can't be bound as params; whitelist against the real schema.
    if table not in tables(con):
        raise ValueError(f"Unknown table: {table!r}")


def read_df(con: sqlite3.Connection, sql: str, params: tuple | dict = ()) -> pd.DataFrame:
    return pd.read_sql(sql, con, params=params)


def upsert_df(con: sqlite3.Connection, table: str, df: pd.DataFrame, keys: list[str]) -> int:
    """Insert rows, updating non-key columns on key conflict. Returns rows written."""
    _check_table(con, table)
    if df.empty:
        return 0
    cols = list(df.columns)
    valid = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
    if bad := set(cols) - valid:
        raise ValueError(f"Columns not in {table}: {sorted(bad)}")
    updates = [c for c in cols if c not in keys]
    sql = (
        f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) "
        f"ON CONFLICT ({', '.join(keys)}) "
        + (f"DO UPDATE SET {', '.join(f'{c}=excluded.{c}' for c in updates)}" if updates
           else "DO NOTHING")
    )
    rows = df.astype(object).where(df.notna(), None).itertuples(index=False, name=None)
    with con:
        con.executemany(sql, rows)
    return len(df)


def backup(con: sqlite3.Connection, out_dir: str | Path = "backups", keep: int = 30,
           today: dt.date | None = None) -> Path:
    """Copy DB to backups/psxbot_YYYY-MM-DD.db via SQLite backup API; keep newest `keep`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"psxbot_{(today or dt.date.today()).isoformat()}.db"
    dst = sqlite3.connect(target)
    with dst:
        con.backup(dst)
    dst.close()
    for old in sorted(out_dir.glob("psxbot_*.db"))[:-keep]:
        old.unlink()
    return target


def export(con: sqlite3.Connection, table: str, path: str | Path) -> Path:
    """Write one table to CSV for Excel."""
    _check_table(con, table)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    read_df(con, f"SELECT * FROM {table}").to_csv(path, index=False)
    return path
