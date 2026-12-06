"""Economic Score: global 20-day changes + SBP trend, market and per sector. FR-MACRO-01..04.

Formula: docs/40 Logic/Economic Score.md. Each factor: direction x tanh(change / 5%); mean over
factors, plus 0.3 x rate_cut sensitivity when SBP is cutting (minus when hiking), clipped -1..1.
"""

from __future__ import annotations

import datetime as dt
import logging
import math
import sqlite3
from collections.abc import Callable

import pandas as pd

from psxbot import db
from psxbot.config import Config

log = logging.getLogger(__name__)

WINDOW = 20  # trading days
SCALE = 0.05
RATE_W = 0.3
STALE_DAYS = 45


def _yf_close(ticker: str) -> pd.Series:
    import yfinance as yf  # lazy: slow import, network-only

    return yf.Ticker(ticker).history(period="3mo")["Close"]


def changes(cfg: Config, con: sqlite3.Connection | None = None, today: dt.date | None = None,
            history: Callable[[str], pd.Series] = _yf_close) -> dict[str, float | None]:
    """FR-MACRO-01/04: 20-day % change per factor; None (scored as 0) + warning on failure."""
    out: dict[str, float | None] = {}
    for key, ticker in cfg.macro.get("tickers", {}).items():
        try:
            c = history(ticker).dropna()
            if len(c) <= WINDOW:
                raise ValueError(f"only {len(c)} closes")
            out[key] = float(c.iloc[-1] / c.iloc[-1 - WINDOW] - 1)
        except Exception as e:  # any download/shape problem -> 0, never stop the run
            log.warning("Macro %s (%s) download failed: %s; scored 0", key, ticker, e)
            out[key] = None
    if con is not None:
        day = (today or dt.date.today()).isoformat()
        rows = pd.DataFrame([{"date": day, "key": f"chg20_{k}", "value": v, "source": "yfinance"}
                             for k, v in out.items() if v is not None])
        db.upsert_df(con, "macro_inputs", rows, ["date", "key"])
    return out


def _score(chg: dict[str, float | None], sens: dict[str, float], rate_trend: float) -> float:
    parts = [sens.get(k, 0) * math.tanh((v or 0) / SCALE) for k, v in chg.items()]
    base = sum(parts) / len(parts) if parts else 0.0
    rate = RATE_W * -rate_trend * sens.get("rate_cut", 0)  # trend -1 = cutting
    return max(-1.0, min(1.0, base + rate))


def scores(chg: dict[str, float | None], cfg: Config) -> dict[str, float]:
    """FR-MACRO-02/03: {"market": m, sector: s, ...}."""
    trend = cfg.macro.get("sbp_rate_trend") or 0
    out = {"market": _score(chg, cfg.macro.get("market_direction", {}), trend)}
    out |= {sec: _score(chg, row, trend) for sec, row in cfg.sector_sensitivity.items()}
    return out


def stock_score(sc: dict[str, float], cfg: Config, symbol: str) -> float:
    """Sector score when the stock's sector has a sensitivity row, else market."""
    return sc.get(cfg.companies.get(symbol, {}).get("sector", ""), sc["market"])


def stale(cfg: Config, today: dt.date) -> bool:
    """Warn when manual inputs (SBP rate, CPI, IMF) are older than 45 days."""
    lu = cfg.macro.get("last_updated")
    if lu is None:
        log.warning("macro.last_updated not set in config; manual inputs may be stale")
        return True
    lu = lu if isinstance(lu, dt.date) else dt.date.fromisoformat(str(lu))
    if (today - lu).days > STALE_DAYS:
        log.warning("Manual macro inputs last updated %s (> %d days); update config.yaml",
                    lu, STALE_DAYS)
        return True
    return False
