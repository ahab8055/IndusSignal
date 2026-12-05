"""Seeded synthetic OHLCV for offline demo + tests. FR-DATA-05."""

from __future__ import annotations

import datetime as dt
import zlib

import numpy as np
import pandas as pd


def make_ohlcv(symbol: str, days: int = 500, seed: int | None = None,
               end: dt.date | None = None, start_price: float = 100.0) -> pd.DataFrame:
    """Geometric random walk on business days. Same symbol + seed -> same frame."""
    rng = np.random.default_rng(zlib.crc32(symbol.encode()) if seed is None else seed)
    dates = pd.bdate_range(end=end or dt.date.today(), periods=days)
    close = start_price * np.exp(np.cumsum(rng.normal(0.0003, 0.018, days)))
    open_ = np.r_[start_price, close[:-1]] * np.exp(rng.normal(0, 0.005, days))
    spread = np.abs(rng.normal(0, 0.01, days))
    high = np.maximum(open_, close) * (1 + spread)
    low = np.minimum(open_, close) * (1 - spread)
    volume = rng.integers(50_000, 2_000_000, days).astype(float)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume},
        index=pd.DatetimeIndex(dates, name="date"),
    ).round({"open": 2, "high": 2, "low": 2, "close": 2})
