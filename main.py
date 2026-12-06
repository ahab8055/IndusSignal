"""CLI entry point. FR-UI-01. Commands: demo (FR-DATA-05), export (FR-EVAL-03),
backtest (FR-EVAL-01/02), train (FR-ML-03..05)."""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys
from pathlib import Path

import pandas as pd

from psxbot import backtest, db, ml_model, prices
from psxbot.config import load_config
from psxbot.synthetic import make_ohlcv

log = logging.getLogger("psxbot")


def setup_logging(log_dir: str | Path = "logs") -> None:
    # shortcut: no 90-day log pruning yet, added with the daily run in Phase 6.
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO, force=True,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(Path(log_dir) / f"run_{dt.date.today()}.log"),
                  logging.StreamHandler()],
    )


def cmd_demo(args: argparse.Namespace) -> int:
    """Offline run on synthetic prices: no network (FR-DATA-05)."""
    cfg = load_config(args.config)
    con = db.connect(":memory:")
    today = dt.date.today()
    rows = []
    for sym in cfg.watchlist:
        df = make_ohlcv(sym, 300, end=today)
        prices._store(con, sym, df, "synthetic", today)
        df = prices.adjust(df, [a for a in cfg.corporate_actions if a.symbol == sym])
        rows.append({"symbol": sym, "date": df.index[-1].date(), "close": df.close.iloc[-1],
                     "ret_20d_%": 100 * (df.close.iloc[-1] / df.close.iloc[-21] - 1)})
    print("DEMO — synthetic data, not real prices\n")
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    return 0


def cmd_backtest(args: argparse.Namespace) -> int:
    """FR-EVAL-01/02: technical strategy vs buy-and-hold, after costs, on adjusted prices."""
    cfg = load_config(args.config)
    con = db.connect(args.db)
    sym = args.symbol.upper()
    df = prices.get_prices(con, sym, cfg.lookback_days, cfg.corporate_actions)
    res = backtest.run(df, cfg)
    backtest.save_run(con, sym, res, cfg)
    st, bh = res["stats"], res["buy_and_hold"]
    print(f"Backtest {sym} {st['start']} → {st['end']} (after costs, pre-tax)\n")
    print(pd.DataFrame({
        "strategy": [st["total_return"], st["cagr"], st["max_drawdown"]],
        "buy_and_hold": [bh["total_return"], bh["cagr"], bh["max_drawdown"]],
    }, index=["total return %", "CAGR %", "max drawdown %"]).mul(100).round(2).to_string())
    print(f"\ntrades {st['trades']}, win rate {100 * st['win_rate']:.1f}%, "
          f"costs paid Rs {st['total_costs']:,.0f}")
    return 0


def cmd_train(args: argparse.Namespace) -> int:
    """FR-ML-03..05: walk-forward accuracy next to baseline (NFR-04), edge gate, saved model."""
    cfg = load_config(args.config)
    con = db.connect(args.db)
    frames, failures = prices.get_watchlist_prices(con, cfg.watchlist, cfg.lookback_days,
                                                   cfg.corporate_actions)
    trade_value = cfg.risk.account_pkr * cfg.risk.max_position
    meta = ml_model.load_or_train(frames, cfg.costs, trade_value, dt.date.today(),
                                  force=args.force)
    print(f"Model {meta['version']} ({meta.get('rows', '?')} labeled rows, "
          f"{len(frames)} stocks)")
    if failures:
        print(f"Skipped (data failed): {', '.join(failures)}")
    print(meta["reason"])
    for sym, s in ml_model.scores(meta, frames).items():
        print(f"  {sym:8} {'n/a' if s is None else f'{s:+.2f}'}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    con = db.connect(args.db)
    path = db.export(con, args.table, args.out or f"data/export/{args.table}.csv")
    print(f"Wrote {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="main.py", description="PSX analysis bot (signals only)")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--db", default="data/psxbot.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run on synthetic data, offline").set_defaults(fn=cmd_demo)
    bt = sub.add_parser("backtest", help="backtest the short-term technical strategy")
    bt.add_argument("symbol")
    bt.set_defaults(fn=cmd_backtest)
    tr = sub.add_parser("train", help="walk-forward test + train the ML model")
    tr.add_argument("--force", action="store_true", help="retrain even if model < 7 days old")
    tr.set_defaults(fn=cmd_train)
    ex = sub.add_parser("export", help="write a DB table to CSV")
    ex.add_argument("table")
    ex.add_argument("--out")
    ex.set_defaults(fn=cmd_export)
    args = p.parse_args(argv)
    setup_logging()
    try:
        return args.fn(args)
    except ValueError as e:
        log.error("%s", e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
