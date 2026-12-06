"""Daily OHLCV: local CSV -> same-day DB cache -> psxdata. Raw stored, adjusted on read.

FR-DATA-01..04, FR-DATA-06, NFR-02, NFR-03. Corporate actions: docs/40 Logic/Corporate Actions.md.
"""

from __future__ import annotations

import datetime as dt
import logging
import sqlite3
from collections.abc import Iterable
from pathlib import Path

import pandas as pd
import psxdata

from psxbot import db
from psxbot.config import CorporateAction

log = logging.getLogger(__name__)

OHLCV = ["open", "high", "low", "close", "volume"]
GAP_WARN = 0.15
OVERLAP_DAYS = 10


class DataSourceError(RuntimeError):
    """Source returned data in an unexpected shape (NFR-03): stop, don't guess."""


def clean(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """FR-DATA-03: check columns, drop anomalies, dedupe dates, sort. Date-indexed."""
    if missing := {"date", *OHLCV} - set(df.columns):
        raise DataSourceError(
            f"{source}: missing columns {sorted(missing)}; got {sorted(df.columns)}"
        )
    out = df.copy()
    if "is_anomaly" in out.columns:
        out = out[~out["is_anomaly"].fillna(False).astype(bool)]
    out["date"] = pd.to_datetime(out["date"]).dt.normalize()
    out = out.drop_duplicates("date", keep="last").sort_values("date").set_index("date")
    return out[OHLCV].astype(float)


def _store(con: sqlite3.Connection, symbol: str, df: pd.DataFrame, source: str,
           today: dt.date) -> None:
    rows = df.reset_index().assign(
        symbol=symbol, date=lambda d: d["date"].dt.date.astype(str), is_anomaly=0,
        source=source, fetched_at=today.isoformat(),
    )
    db.upsert_df(con, "prices", rows, ["symbol", "date"])


def _from_db(con: sqlite3.Connection, symbol: str, start: dt.date) -> pd.DataFrame:
    df = db.read_df(con, "SELECT date, open, high, low, close, volume FROM prices "
                         "WHERE symbol = ? AND date >= ?", (symbol, start.isoformat()))
    return clean(df, "db")


def fetch_raw(con: sqlite3.Connection, symbol: str, days: int, today: dt.date | None = None,
              csv_dir: str | Path = "data/csv") -> pd.DataFrame:
    """Unadjusted clean bars for the last `days` calendar days.

    Order: data/csv/SYMBOL.csv (FR-DATA-02) -> DB if fetched today (FR-DATA-04) -> psxdata
    (only recent bars when the DB already holds the history).
    """
    today = today or dt.date.today()
    start = today - dt.timedelta(days=days)
    csv = Path(csv_dir) / f"{symbol}.csv"
    if csv.exists():
        df = clean(pd.read_csv(csv), str(csv))
        _store(con, symbol, df, "csv", today)
        return df[df.index >= pd.Timestamp(start)]

    last = con.execute("SELECT MAX(fetched_at) FROM prices WHERE symbol = ? AND source = ?",
                       (symbol, "psxdata")).fetchone()[0]
    if last == today.isoformat():
        return _from_db(con, symbol, start)

    # Raw bars never change once stored, so with full history in the DB only the last few
    # days are fetched (NFR-01). Overlap re-fetches recent bars in case PSX corrected them.
    first, last_bar = con.execute("SELECT MIN(date), MAX(date) FROM prices WHERE symbol = ? "
                                  "AND source = ?", (symbol, "psxdata")).fetchone()
    incremental = first is not None and first <= (start + dt.timedelta(days=7)).isoformat()
    fetch_from = (dt.date.fromisoformat(last_bar) - dt.timedelta(days=OVERLAP_DAYS)
                  if incremental else start)
    df = clean(psxdata.stocks(symbol, start=fetch_from, end=today), f"psxdata {symbol}")
    if df.empty:
        raise ValueError(f"psxdata returned no rows for {symbol}")
    _store(con, symbol, df, "psxdata", today)
    return _from_db(con, symbol, start) if incremental else df


def adjust(raw: pd.DataFrame, actions: Iterable[CorporateAction]) -> pd.DataFrame:
    """Back-adjust bars before each ex_date. Returns a new frame; raw is untouched."""
    out = raw.copy()
    for a in sorted(actions, key=lambda a: a.ex_date):
        before = out.index < pd.Timestamp(a.ex_date)
        if not before.any():
            continue
        vol_factor = 1.0
        if a.type == "bonus":
            factor = 1 / (1 + a.ratio)
            vol_factor = 1 + a.ratio
        elif a.type == "split":
            factor = 1 / a.ratio
            vol_factor = a.ratio
        else:  # dividend / right: (P_prev - D) / P_prev on raw close before ex_date
            p_prev = raw.loc[raw.index < pd.Timestamp(a.ex_date), "close"].iloc[-1]
            factor = (p_prev - a.amount) / p_prev
        out.loc[before, ["open", "high", "low", "close"]] *= factor
        out.loc[before, "volume"] *= vol_factor
    return out


def gap_warnings(symbol: str, raw: pd.DataFrame,
                 actions: Iterable[CorporateAction]) -> list[dt.date]:
    """Dates with an overnight gap > 15% and no corporate action entered. Warn, not fail."""
    known = {pd.Timestamp(a.ex_date) for a in actions}
    gap = (raw["open"] / raw["close"].shift(1) - 1).abs()
    bad = [d.date() for d in gap[gap > GAP_WARN].index if d not in known]
    for d in bad:
        log.warning("%s: unexplained gap > 15%% on %s; add a corporate_actions entry?", symbol, d)
    return bad


def sync_corporate_actions(con: sqlite3.Connection, actions: list[CorporateAction]) -> None:
    """Mirror config list into the corporate_actions table (config is source of truth)."""
    with con:
        con.execute("DELETE FROM corporate_actions")
    rows = pd.DataFrame([a.model_dump() for a in actions],
                        columns=["symbol", "ex_date", "type", "ratio", "amount"])
    rows["ex_date"] = rows["ex_date"].astype(str)
    db.upsert_df(con, "corporate_actions", rows, ["symbol", "ex_date", "type"])


def get_prices(con: sqlite3.Connection, symbol: str, days: int,
               actions: list[CorporateAction], today: dt.date | None = None,
               csv_dir: str | Path = "data/csv") -> pd.DataFrame:
    """Adjusted, clean OHLCV for one symbol."""
    raw = fetch_raw(con, symbol, days, today, csv_dir)
    mine = [a for a in actions if a.symbol == symbol]
    gap_warnings(symbol, raw, mine)
    return adjust(raw, mine)


def get_watchlist_prices(con: sqlite3.Connection, symbols: list[str], days: int,
                         actions: list[CorporateAction], today: dt.date | None = None,
                         csv_dir: str | Path = "data/csv",
                         ) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    """NFR-02: a failing stock is skipped and reported; a format change (NFR-03) stops the run."""
    sync_corporate_actions(con, actions)
    out, failures = {}, {}
    for s in symbols:
        try:
            out[s] = get_prices(con, s, days, actions, today, csv_dir)
        except DataSourceError:
            raise
        except Exception as e:  # noqa: BLE001 - any per-stock failure is skipped (NFR-02)
            log.error("%s: price fetch failed: %s", s, e)
            failures[s] = str(e)
    return out, failures


def get_index(con: sqlite3.Connection, name: str = "KSE100", days: int = 750,
              today: dt.date | None = None, csv_dir: str | Path = "data/csv") -> pd.Series:
    """FR-DATA-06: index close. psxdata.stocks(name) first, else data/csv/NAME.csv."""
    today = today or dt.date.today()
    start = today - dt.timedelta(days=days)
    try:
        df = psxdata.stocks(name, start=start, end=today)
        close = clean(df, f"psxdata {name}")["close"]
        if close.empty:
            raise ValueError("no rows")
    except Exception as e:  # noqa: BLE001 - any failure -> try CSV fallback
        csv = Path(csv_dir) / f"{name}.csv"
        if not csv.exists():
            raise ValueError(f"{name}: psxdata failed ({e}) and no {csv}") from e
        raw = pd.read_csv(csv)
        if not {"date", "close"} <= set(raw.columns):
            raise DataSourceError(f"{csv}: need columns date, close") from e
        close = raw.assign(date=pd.to_datetime(raw["date"])).drop_duplicates(
            "date", keep="last").set_index("date").sort_index()["close"].astype(float)
    close = close[close.index >= pd.Timestamp(start)]
    rows = pd.DataFrame({"index_name": name, "date": close.index.date.astype(str),
                         "close": close.values, "fetched_at": today.isoformat()})
    db.upsert_df(con, "index_prices", rows, ["index_name", "date"])
    return close
