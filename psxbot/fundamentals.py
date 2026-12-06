"""Valuation score from the PSX screener vs sector median. FR-FUND-01..03.

Formula: docs/40 Logic/Fundamentals Score.md. P/E and dividend yield only: the screener has
no ROE (decided 2026-12-06). Config overrides win. No metric -> None, weight shared out.
"""

from __future__ import annotations

import datetime as dt
import logging
import math
import sqlite3

import pandas as pd
import psxdata

from psxbot import db
from psxbot.config import Config

log = logging.getLogger(__name__)

METRICS = {"pe": "pe_ratio", "dividend_yield": "dividend_yield"}
MIN_PEERS = 3


def fetch_screener() -> pd.DataFrame:
    """FR-FUND-01: full PSX screener; empty on failure (factor then drops out)."""
    try:
        scr = psxdata.screener()
    except Exception as e:  # network / site change: warn, never stop the run
        log.warning("PSX screener download failed: %s; fundamentals left out", e)
        return pd.DataFrame(columns=["symbol", "sector", *METRICS.values()])
    if missing := {"symbol", "sector", *METRICS.values()} - set(scr.columns):
        log.warning("PSX screener missing columns %s; fundamentals left out", sorted(missing))
        return pd.DataFrame(columns=["symbol", "sector", *METRICS.values()])
    return scr


def metrics(scr: pd.DataFrame, cfg: Config, symbol: str) -> tuple[dict[str, float], str]:
    """FR-FUND-02: screener values with config overrides on top. Returns (values, source)."""
    row = scr[scr.symbol == symbol]
    out = {} if row.empty else {k: float(row[c].iloc[0]) for k, c in METRICS.items()
                                if pd.notna(row[c].iloc[0])}
    ov = {k: float(v) for k, v in cfg.fundamentals_overrides.get(symbol, {}).items()
          if k in METRICS}
    return out | ov, "override" if ov else "screener"


def _median(scr: pd.DataFrame, sector, col: str) -> float | None:
    vals = scr.loc[scr.sector == sector, col].dropna()
    if col == "pe_ratio":
        vals = vals[vals > 0]
    if len(vals) < MIN_PEERS or vals.median() <= 0:
        return None
    return float(vals.median())


def score(m: dict[str, float], scr: pd.DataFrame, symbol: str) -> float | None:
    """FR-FUND-03: mean of tanh(relative gap to sector median); low P/E, high yield = good."""
    row = scr[scr.symbol == symbol]
    if row.empty:
        return None
    sector = row.sector.iloc[0]
    parts = []
    pe, med_pe = m.get("pe"), _median(scr, sector, "pe_ratio")
    if pe is not None and pe > 0 and med_pe:  # negative P/E (loss) is not cheap: skip
        parts.append(math.tanh((med_pe - pe) / med_pe))
    y, med_y = m.get("dividend_yield"), _median(scr, sector, "dividend_yield")
    if y is not None and med_y:
        parts.append(math.tanh((y - med_y) / med_y))
    return sum(parts) / len(parts) if parts else None


def snapshot(con: sqlite3.Connection, today: dt.date, rows: dict[str, tuple[dict, str]]) -> int:
    """Archive today's values daily (no free history exists)."""
    df = pd.DataFrame([{"date": today.isoformat(), "symbol": s, "pe": m.get("pe"),
                        "dividend_yield": m.get("dividend_yield"), "source": src}
                       for s, (m, src) in rows.items() if m])
    return db.upsert_df(con, "fundamentals_snapshots", df, ["date", "symbol"])


def scores(con: sqlite3.Connection, cfg: Config, symbols: list[str], today: dt.date,
           scr: pd.DataFrame | None = None) -> dict[str, float | None]:
    scr = fetch_screener() if scr is None else scr
    rows = {s: metrics(scr, cfg, s) for s in symbols}
    snapshot(con, today, rows)
    return {s: score(m, scr, s) for s, (m, _) in rows.items()}
