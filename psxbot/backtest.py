"""Hand-written, cost-aware backtest of the short-term technical strategy. FR-EVAL-01/02, NFR-05.

Signal on day D's close -> fill at D+1 open (no same-bar fill). ATR stop / 2R target.
Returns pre-tax (CGT excluded), standard Finqalab rates (docs/40 Logic/Trading Costs.md).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import sqlite3
from typing import Any

import pandas as pd

from psxbot import db
from psxbot.costs import side_cost, warn_unconfirmed
from psxbot.technical import indicators, score_series


def _buy_shares(cash: float, price: float, costs: dict) -> int:
    shares = math.floor(cash / (price * 1.01))  # 1% headroom for costs
    while shares > 0 and shares * price + side_cost(price, shares, costs) > cash:
        shares -= 1
    return shares


def simulate(df: pd.DataFrame, entries: pd.Series, exits: pd.Series, atr: pd.Series,
             costs: dict, capital: float, stop_mult: float = 2.0, rr: float = 2.0,
             ) -> tuple[pd.DataFrame, pd.Series]:
    """Long-only, one position, all cash. entries/exits/atr are known at day D's close."""
    o, h, lo, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    ent, ex, a = entries.to_numpy(bool), exits.to_numpy(bool), atr.to_numpy(float)
    cash, shares, trades, equity = capital, 0, [], [capital]
    pos: dict[str, Any] = {}

    def close_pos(i: int, price: float, why: str) -> None:
        nonlocal cash, shares
        cost = side_cost(price, shares, costs)
        cash += shares * price - cost
        trades.append({**pos, "exit_date": df.index[i], "exit": price, "reason": why,
                       "costs": pos["costs"] + cost,
                       "pnl": shares * (price - pos["entry"]) - pos["costs"] - cost})
        shares = 0

    for i in range(1, len(df)):
        if shares and ex[i - 1]:
            close_pos(i, o[i], "sell signal")
        if not shares and ent[i - 1] and a[i - 1] > 0:
            n = _buy_shares(cash, o[i], costs)
            if n:
                cost = side_cost(o[i], n, costs)
                cash -= n * o[i] + cost
                shares = n
                stop = o[i] - stop_mult * a[i - 1]
                pos = {"entry_date": df.index[i], "entry": o[i], "shares": n, "stop": stop,
                       "target": o[i] + rr * (o[i] - stop), "costs": cost}
        if shares:
            if lo[i] <= pos["stop"]:  # stop checked first when both hit: conservative
                close_pos(i, min(o[i], pos["stop"]), "stop")
            elif h[i] >= pos["target"]:
                close_pos(i, max(o[i], pos["target"]), "target")
        equity.append(cash + shares * c[i])
    if shares:
        close_pos(len(df) - 1, c[-1], "end of data")
        equity[-1] = cash
    return pd.DataFrame(trades), pd.Series(equity, index=df.index, name="equity")


def _curve_stats(equity: pd.Series) -> dict[str, float]:
    years = max((equity.index[-1] - equity.index[0]).days / 365.25, 1 / 365.25)
    total = equity.iloc[-1] / equity.iloc[0] - 1
    return {"total_return": total, "cagr": (1 + total) ** (1 / years) - 1,
            "max_drawdown": float((equity / equity.cummax() - 1).min())}


def buy_and_hold_equity(df: pd.DataFrame, costs: dict, capital: float) -> pd.Series:
    """Buy first open, sell last close, same costs."""
    entries = pd.Series(False, index=df.index)
    entries.iloc[0] = True  # fills at bar 1 open
    _, eq = simulate(df, entries, pd.Series(False, index=df.index),
                     pd.Series(1e18, index=df.index), costs, capital)  # stop never hit
    return eq


def buy_and_hold(df: pd.DataFrame, costs: dict, capital: float) -> dict[str, float]:
    return _curve_stats(buy_and_hold_equity(df, costs, capital))


def run(df: pd.DataFrame, cfg, capital: float | None = None) -> dict[str, Any]:
    """FR-EVAL-01/02: strategy stats next to buy-and-hold, after costs."""
    warn_unconfirmed(cfg.costs)
    capital = capital or cfg.risk.account_pkr
    ind = indicators(df)
    s = score_series(ind, "short")
    entries = (s > cfg.thresholds["buy"]) & ind["sma50"].notna()
    exits = s < cfg.thresholds["sell"]
    trades, eq = simulate(df, entries, exits, ind["atr14"], cfg.costs, capital)
    stats = _curve_stats(eq) | {
        "trades": len(trades),
        "win_rate": float((trades["pnl"] > 0).mean()) if len(trades) else 0.0,
        "total_costs": float(trades["costs"].sum()) if len(trades) else 0.0,
        "start": str(df.index[0].date()), "end": str(df.index[-1].date()),
    }
    bh_eq = buy_and_hold_equity(df, cfg.costs, capital)
    return {"stats": stats, "buy_and_hold": _curve_stats(bh_eq),
            "trades": trades, "equity": eq, "bh_equity": bh_eq}


def costs_version(costs: dict) -> str:
    return hashlib.sha1(json.dumps(costs, sort_keys=True, default=str).encode()).hexdigest()[:8]


def save_run(con: sqlite3.Connection, symbol: str, result: dict, cfg) -> None:
    row = pd.DataFrame([{
        "run_at": dt.datetime.now().isoformat(timespec="seconds"), "symbol": symbol,
        "params": json.dumps({"thresholds": cfg.thresholds, "stop_atr": 2.0, "rr": 2.0}),
        "stats": json.dumps({"strategy": result["stats"], "buy_and_hold": result["buy_and_hold"]}),
        "costs_version": costs_version(cfg.costs),
    }])
    db.upsert_df(con, "backtest_runs", row, ["run_id"])
