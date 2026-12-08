"""Signal log + realised returns + hit rate. FR-EVAL-03/04.

`signals` is the only honest record of how good the bot is: one row per (date, symbol,
horizon); a same-day rerun replaces that day's row. Returns use adjusted closes on read.
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3

import pandas as pd

from psxbot import db, prices
from psxbot.config import Config
from psxbot.costs import side_cost
from psxbot.signals import Signal

HORIZONS = {"ret_5d": 5, "ret_20d": 20}  # trading days


def log(con: sqlite3.Connection, sigs: list[Signal], today: dt.date, model_version: str | None,
        news_model: str | None) -> int:
    """FR-EVAL-03: append every issued signal."""
    df = pd.DataFrame([{
        "date": today.isoformat(), "symbol": s.symbol, "horizon": s.horizon,
        "action": s.action, "score": s.score if s.score is not None else 0.0,
        "confidence": s.confidence, "price": s.price, "stop": s.stop, "target": s.target,
        "factor_scores": json.dumps(s.factor_scores), "model_version": model_version,
        "news_model": news_model, "reasons": json.dumps(s.reasons), "shares": s.shares,
    } for s in sigs])
    return db.upsert_df(con, "signals", df, ["date", "symbol", "horizon"])


def fill_returns(con: sqlite3.Connection, cfg: Config) -> int:
    """FR-EVAL-04: close(t+n trading days) / close(t) - 1 once that bar exists."""
    todo = db.read_df(con, "SELECT id, date, symbol, ret_5d, ret_20d FROM signals "
                           "WHERE ret_5d IS NULL OR ret_20d IS NULL")
    filled = 0
    for sym, rows in todo.groupby("symbol"):
        start = dt.date.fromisoformat(rows.date.min())
        raw = prices._from_db(con, sym, start)
        if raw.empty:
            continue
        close = prices.adjust(raw, [a for a in cfg.corporate_actions if a.symbol == sym]).close
        for r in rows.itertuples():
            pos = close.index.searchsorted(pd.Timestamp(r.date), side="right") - 1
            if pos < 0:
                continue
            for col, n in HORIZONS.items():
                if pd.isna(getattr(r, col)) and pos + n < len(close):
                    ret = float(close.iloc[pos + n] / close.iloc[pos] - 1)
                    with con:
                        con.execute(f"UPDATE signals SET {col} = ? WHERE id = ?", (ret, r.id))
                    filled += 1
    return filled


def stats(con: sqlite3.Connection) -> pd.DataFrame:
    """Hit rate per horizon (short: 5-day, long: 20-day): BUY right if > 0, SELL if < 0."""
    df = db.read_df(con, "SELECT horizon, action, ret_5d, ret_20d FROM signals "
                         "WHERE action != 'HOLD'")
    out = []
    for h, col in (("short", "ret_5d"), ("long", "ret_20d")):
        d = df[(df.horizon == h) & df[col].notna()]
        hit = ((d.action == "BUY") & (d[col] > 0)) | ((d.action == "SELL") & (d[col] < 0))
        signed = d[col].where(d.action == "BUY", -d[col])
        out.append({"horizon": h, "return": col, "signals": len(d),
                    "hit_rate": hit.mean() if len(d) else None,
                    "avg_return": signed.mean() if len(d) else None})
    return pd.DataFrame(out)


def _index_returns(con: sqlite3.Connection, name: str, dates: pd.Series,
                   n: int) -> pd.Series:
    """Benchmark return over the same n bars after each signal date; NaN if not yet known."""
    idx = db.read_df(con, "SELECT date, close FROM index_prices WHERE index_name = ? "
                          "ORDER BY date", (name,))
    if idx.empty:
        return pd.Series(float("nan"), index=dates.index)
    close = idx.set_index(pd.to_datetime(idx.date)).close
    out = []
    for d in dates:
        pos = close.index.searchsorted(pd.Timestamp(d), side="right") - 1
        ok = pos >= 0 and pos + n < len(close)
        out.append(close.iloc[pos + n] / close.iloc[pos] - 1 if ok else float("nan"))
    return pd.Series(out, index=dates.index)


def evaluate(con: sqlite3.Connection, cfg: Config, fill: bool = True) -> pd.DataFrame:
    """FR-EVAL-04 / AC-8: per horizon + action, hit rate and return after round-trip costs
    next to the benchmark over the same bars. SELL return = what selling avoided (-ret)."""
    if fill:  # dashboard passes False: read-only (FR-UI-06)
        fill_returns(con, cfg)
    df = db.read_df(con, "SELECT date, horizon, action, price, ret_5d, ret_20d FROM signals "
                         "WHERE action != 'HOLD'")
    trade_value = cfg.risk.account_pkr * cfg.risk.max_position
    rows = []
    for h, col in (("short", "ret_5d"), ("long", "ret_20d")):
        for act in ("BUY", "SELL"):
            d = df[(df.horizon == h) & (df.action == act) & df[col].notna()]
            if d.empty:
                rows.append({"horizon": h, "action": act, "signals": 0})
                continue
            sign = 1 if act == "BUY" else -1
            ret = sign * d[col]
            cost = [2 * side_cost(p, trade_value / p, cfg.costs) / trade_value for p in d.price]
            bench = sign * _index_returns(con, cfg.benchmark, d.date, HORIZONS[col])
            after = ret - cost
            rows.append({"horizon": h, "action": act, "signals": len(d),
                         "hit_rate": float((ret > 0).mean()), "avg_return": float(ret.mean()),
                         "after_costs": float(after.mean()),
                         "benchmark": float(bench.mean()) if bench.notna().any() else None,
                         "excess": float((after - bench).mean()) if bench.notna().any()
                         else None})
    return pd.DataFrame(rows)


def days_logged(con: sqlite3.Connection) -> int:
    return con.execute("SELECT COUNT(DISTINCT date) FROM signals").fetchone()[0]


def hit_curve(con: sqlite3.Connection) -> pd.DataFrame:
    """Cumulative hit rate by signal date, one column per horizon with realised returns."""
    sig = db.read_df(con, "SELECT date, horizon, action, ret_5d, ret_20d FROM signals "
                          "WHERE action != 'HOLD'")
    curves = {}
    for h, col in (("short", "ret_5d"), ("long", "ret_20d")):
        d = sig[(sig.horizon == h) & sig[col].notna()].sort_values("date")
        if not d.empty:
            by = (d[col] > 0).where(d.action == "BUY", d[col] < 0).groupby(d.date)
            curves[h] = by.sum().cumsum() / by.size().cumsum()
    return pd.DataFrame(curves)
