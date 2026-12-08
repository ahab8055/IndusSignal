"""Indicators + short/long technical scores with reasons. FR-TECH-01..05, NFR-05.

Every indicator uses only rows up to and including day D (rolling / recursive), so
values for D never change when later rows are appended (NFR-05).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def rma(s: pd.Series, n: int) -> pd.Series:
    """Wilder's moving average: seed = SMA of first n valid values, then recursive (TradingView)."""
    valid = s.dropna()
    out = pd.Series(np.nan, index=s.index)
    if len(valid) < n:
        return out
    seeded = valid.copy()
    seeded.iloc[: n - 1] = np.nan
    seeded.iloc[n - 1] = valid.iloc[:n].mean()
    out.loc[valid.index] = seeded.ewm(alpha=1 / n, adjust=False).mean()
    return out


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    """FR-TECH-01: OHLCV frame -> same frame + indicator columns."""
    c, h, lo, v = df["close"], df["high"], df["low"], df["volume"]
    out = df.copy()
    for n in (20, 50, 200):
        out[f"sma{n}"] = c.rolling(n).mean()
    out["ema12"] = c.ewm(span=12, adjust=False).mean()
    out["ema26"] = c.ewm(span=26, adjust=False).mean()
    out["macd"] = out["ema12"] - out["ema26"]
    out["macd_signal"] = out["macd"].ewm(span=9, adjust=False).mean()
    out["macd_hist"] = out["macd"] - out["macd_signal"]
    delta = c.diff()
    gain, loss = rma(delta.clip(lower=0), 14), rma(-delta.clip(upper=0), 14)
    rsi = 100 - 100 / (1 + gain / loss)  # loss 0 -> inf -> 100
    out["rsi14"] = rsi.mask((gain == 0) & (loss == 0), 50.0)  # flat window -> neutral
    std = c.rolling(20).std(ddof=0)
    out["bb_upper"], out["bb_lower"] = out["sma20"] + 2 * std, out["sma20"] - 2 * std
    tr = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
    tr.iloc[0] = h.iloc[0] - lo.iloc[0]
    out["atr14"] = rma(tr, 14)
    out["vol_ratio"] = v / v.rolling(20).mean()
    out["dist_52w_high"] = c / c.rolling(252, min_periods=20).max() - 1
    out["dist_52w_low"] = c / c.rolling(252, min_periods=20).min() - 1
    out["ret_1d"] = c.pct_change()
    out["ret_126"] = c.pct_change(126)
    out["ret_252"] = c.pct_change(252)
    return out


def _short_parts(ind: pd.DataFrame) -> dict[str, pd.Series]:
    """FR-TECH-02 components, each in [-1, 1] (NaN while not enough history)."""
    c = ind["close"]
    trend = (np.sign(c - ind["sma20"]) + np.sign(c - ind["sma50"])) / 2
    momentum = np.tanh(ind["macd_hist"] / ind["atr14"])
    rsi = ind["rsi14"]
    rsi_zone = pd.Series(np.select([rsi < 30, rsi > 70], [1.0, -1.0], 0.0), index=ind.index)
    rsi_zone[rsi.isna()] = np.nan
    volume = np.sign(ind["ret_1d"]) * (ind["vol_ratio"] - 1).clip(0, 1)
    return {"trend": trend.where(ind["sma50"].notna()), "momentum": momentum,
            "rsi": rsi_zone, "volume": volume}


def _long_parts(ind: pd.DataFrame) -> dict[str, pd.Series]:
    """FR-TECH-03 components, each in [-1, 1]."""
    return {
        "sma200": np.tanh((ind["close"] / ind["sma200"] - 1) / 0.10),
        "cross": np.sign(ind["sma50"] - ind["sma200"]),
        "mom_6m": np.tanh(ind["ret_126"] / 0.20),
        "mom_12m": np.tanh(ind["ret_252"] / 0.20),
    }


def score_series(ind: pd.DataFrame, horizon: str = "short") -> pd.Series:
    """Equal-weight mean of available components per day; NaN if none available."""
    parts = _short_parts(ind) if horizon == "short" else _long_parts(ind)
    return pd.DataFrame(parts).mean(axis=1, skipna=True)


def _reasons_short(r: pd.Series) -> list[str]:
    out = []
    if pd.notna(r.sma50):
        sides = [f"{'above' if r.close > r[n] else 'below'} {n.upper()}"
                 for n in ("sma20", "sma50")]
        out.append(f"Price {r.close:.2f} is {' and '.join(sides)}")
    if pd.notna(r.macd_hist):
        out.append(f"MACD histogram {'positive' if r.macd_hist > 0 else 'negative'} "
                   f"({r.macd_hist:.2f}) → momentum {'up' if r.macd_hist > 0 else 'down'}")
    if pd.notna(r.rsi14):
        zone = ("oversold (<30)" if r.rsi14 < 30 else "overbought (>70)" if r.rsi14 > 70
                else "neutral (30–70)")
        out.append(f"RSI14 {r.rsi14:.1f} is {zone}")
    if pd.notna(r.vol_ratio):
        if r.vol_ratio > 1:
            move = "up" if r.ret_1d > 0 else "down"
            out.append(f"Volume {r.vol_ratio:.1f}× 20-day average on a {move} day")
        else:
            out.append(f"Volume {r.vol_ratio:.1f}× 20-day average (no confirmation)")
    return out


def _reasons_long(r: pd.Series) -> list[str]:
    out = []
    if pd.notna(r.sma200):
        pct = 100 * (r.close / r.sma200 - 1)
        out.append(f"Price {abs(pct):.1f}% {'above' if pct > 0 else 'below'} 200-day average")
        out.append("SMA50 above SMA200 (golden-cross regime)" if r.sma50 > r.sma200
                   else "SMA50 below SMA200 (death-cross regime)")
    if pd.notna(r.ret_126):
        out.append(f"6-month return {100 * r.ret_126:+.1f}%")
    if pd.notna(r.ret_252):
        out.append(f"12-month return {100 * r.ret_252:+.1f}%")
    return out


def score(df: pd.DataFrame, horizon: str = "short") -> tuple[float | None, list[str]]:
    """FR-TECH-02/03/04: latest score in [-1, 1] (None if no history) + plain-language reasons."""
    ind = indicators(df)
    s = score_series(ind, horizon).iloc[-1]
    r = ind.iloc[-1]
    reasons = _reasons_short(r) if horizon == "short" else _reasons_long(r)
    return (None if pd.isna(s) else float(s)), reasons


def pressure(df: pd.DataFrame, n: int = 20) -> dict | None:
    """FR-TECH-05: estimated buy vs sell share of traded volume over the last n bars.

    A bar closing at its high counts as all buying, at its low all selling, a flat bar
    half each. An estimate from daily bars, not a count of real buyers and sellers.
    """
    d = df.tail(n)
    if d.empty:
        return None
    rng = d["high"] - d["low"]
    buy = ((d["close"] - d["low"]) / rng).where(rng > 0, 0.5) * d["volume"]

    def part(b: float, v: float) -> dict:
        pct = b / v if v > 0 else 0.5
        return {"buy_pct": pct, "sell_pct": 1 - pct, "buy_volume": b, "sell_volume": v - b}

    return {"days": len(d), **part(float(buy.sum()), float(d["volume"].sum())),
            "last": part(float(buy.iloc[-1]), float(d["volume"].iloc[-1]))}
