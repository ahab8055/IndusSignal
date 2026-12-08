"""CLI entry point. FR-UI-01. Commands: demo (FR-DATA-05), export (FR-EVAL-03),
backtest (FR-EVAL-01/02), train (FR-ML-03..05), analyze (FR-SIG, FR-UI-02..04),
daily (NFR-02, FR-UI-05), schedule (NFR-02), evaluate (FR-EVAL-04)."""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from psxbot import (
    alerts,
    backtest,
    db,
    fundamentals,
    llm,
    macro,
    ml_model,
    news,
    prices,
    report,
    sentiment,
    signals,
    technical,
    tracker,
)
from psxbot.config import load_config
from psxbot.synthetic import make_ohlcv

log = logging.getLogger("psxbot")
PKT = dt.timezone(dt.timedelta(hours=5))  # no DST; fixed offset needs no tzdata on Windows


def setup_logging(log_dir: str | Path = "logs", keep_days: int = 90) -> None:
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    cutoff = f"run_{dt.date.today() - dt.timedelta(days=keep_days)}.log"
    for old in Path(log_dir).glob("run_*.log"):
        if old.name < cutoff:  # ISO dates sort as text
            old.unlink()
    logging.basicConfig(
        level=logging.INFO, force=True,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(Path(log_dir) / f"run_{dt.date.today()}.log"),
                  logging.StreamHandler()],
    )


def _bar_date(frames: dict[str, pd.DataFrame]) -> dt.date:
    """Signals are dated by the latest price bar they use, not the run date."""
    return max(df.index[-1].date() for df in frames.values())


def _run(cfg, con, frames: dict[str, pd.DataFrame], today: dt.date, warnings: list[str], *,
         ml_meta: dict | None = None, news_choice: str | None = None, use_macro: bool = False,
         use_fund: bool = False, demo: bool = False,
         config_paths: tuple = ()) -> tuple[list[signals.Signal], Path]:
    """Factors -> signals (FR-SIG) -> signals table (FR-EVAL-03/04) -> report (FR-UI-02..04)."""
    bar = _bar_date(frames)
    ml = ml_model.scores(ml_meta, frames) if ml_meta else {}
    news_sc: dict = {}
    if news_choice and news.collect(con, cfg, today):
        sentiment.score_unscored(con, news_choice, cfg, today)
        lookback = cfg.news.get("lookback_days", 7)
        news_sc = {s: sentiment.stock_score(con, s, today, lookback) for s in frames}
    elif news_choice:
        news_choice = None  # every feed failed: factor left out, warning already logged
    mac = None
    if use_macro:
        macro.stale(cfg, today)
        mac = macro.scores(macro.changes(cfg, con, today), cfg)
    fund = fundamentals.scores(con, cfg, list(frames), today) if use_fund else {}

    sigs = []
    for sym, df in frames.items():
        price = float(df.close.iloc[-1])
        atr = float(technical.indicators(df)["atr14"].iloc[-1])
        common = {"ml": ml.get(sym), "news": news_sc.get(sym, (None, []))[0],
                  "economic": macro.stock_score(mac, cfg, sym) if mac else None,
                  "fundamentals": fund.get(sym)}
        for h in ("short", "long"):
            t, reasons = technical.score(df, h)
            sigs.append(signals.build(sym, h, {"technical": t, **common}, price, atr, cfg,
                                      reasons))
    tracker.log(con, sigs, bar, (ml_meta or {}).get("version"), news_choice)
    tracker.fill_returns(con, cfg)
    ctx = {"title": f"PSX signals {bar}" + (" (DEMO)" if demo else ""), "date": bar,
           "demo": demo, "signals": sigs, "news_model": news_choice,
           "headlines": {s: v[1] for s, v in news_sc.items()},
           "ml": ml_meta or {"reason": "ML off for this run."},
           "stats": tracker.stats(con), "warnings": list(warnings),
           "config_hash": report.config_hash(*config_paths),
           "data_dates": {s: df.index[-1].date() for s, df in frames.items()}}
    md, html_path = report.write(ctx, prefix="demo_" if demo else "")
    print(f"{ctx['title']} — signals only, no orders. Not financial advice.\n")
    print(report.table(sigs))
    print(f"\nReport: {md}  {html_path}")
    return sigs, md


def cmd_demo(args: argparse.Namespace) -> int:
    """AC-1: offline end-to-end on synthetic prices (FR-DATA-05); technical factor only."""
    cfg = load_config(args.config)
    con = db.connect(":memory:")
    today = dt.date.today()
    frames = {}
    for sym in cfg.watchlist:
        df = make_ohlcv(sym, 300, end=today)
        prices._store(con, sym, df, "synthetic", today)
        frames[sym] = prices.adjust(df, [a for a in cfg.corporate_actions if a.symbol == sym])
    _run(cfg, con, frames, today, args.warnings, demo=True,
         config_paths=(args.config, "user_settings.yaml"))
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


def _live(args: argparse.Namespace, *, symbols: list[str] | None = None, llm_cli=None,
          no_news=False, no_macro=False, no_fund=False, skip_if_logged=False,
          allow_train=True):
    """Live pipeline shared by analyze and daily. None when skipped (no new bar)."""
    cfg = load_config(args.config)
    con = db.connect(args.db)
    today = dt.date.today()
    syms = [s.upper() for s in symbols] if symbols else cfg.watchlist
    choice = None if no_news else llm.resolve_choice(llm_cli, cfg)
    if choice and choice != llm.KEYWORDS:
        llm.parse_choice(choice)  # bad --llm -> ValueError -> exit 2 before any download
    frames, failures = prices.get_watchlist_prices(con, syms, cfg.lookback_days,
                                                   cfg.corporate_actions)
    if not frames:
        raise RuntimeError(f"No price data for any stock ({', '.join(failures)})")
    if failures:
        log.warning("Price data failed, no signal: %s", ", ".join(failures))
    bar = _bar_date(frames)
    # Every stock, not any: an on-demand run (FR-UI-07) may have logged only a few for this bar.
    logged = {r[0] for r in con.execute("SELECT DISTINCT symbol FROM signals WHERE date = ?",
                                        (bar.isoformat(),))}
    if skip_if_logged and set(frames) <= logged:
        log.info("skipped: no new bar since %s (holiday/weekend)", bar)
        return None
    try:
        prices.get_index(con, cfg.benchmark, cfg.lookback_days)  # for evaluate (FR-EVAL-04)
    except Exception as e:  # benchmark is for evaluation only; never block signals
        log.warning("%s download failed: %s", cfg.benchmark, e)
    trade_value = cfg.risk.account_pkr * cfg.risk.max_position
    meta = ml_model.load_or_train(frames, cfg.costs, trade_value, today,
                                  allow_train=allow_train)
    sigs, md = _run(cfg, con, frames, today, args.warnings, ml_meta=meta, news_choice=choice,
                    use_macro=not no_macro, use_fund=not no_fund,
                    config_paths=(args.config, "user_settings.yaml"))
    return con, bar, sigs, md


def cmd_analyze(args: argparse.Namespace) -> int:
    """AC-2: live signals for the watchlist with reasons, stop, size. Never places orders."""
    _live(args, symbols=args.symbols, llm_cli=args.llm, no_news=args.no_news,
          no_macro=args.no_macro, no_fund=args.no_fundamentals)
    return 0


def cmd_daily(args: argparse.Namespace) -> int:
    """Scheduled run (started by `schedule`, NFR-02): skip without a new bar, full pipeline, backup,
    Telegram summary; any failure -> Telegram alert + exit 1 (FR-UI-05)."""
    try:
        out = _live(args, skip_if_logged=True)
        if out is None:
            return 0
        con, bar, sigs, md = out
        db.backup(con)
        alerts.send(alerts.summary(sigs, bar, md, len(args.warnings)))
        return 0
    except Exception as e:  # noqa: BLE001 - every failure must alert
        log.exception("Daily run failed")
        alerts.send(alerts.failure(e))
        return 1


def _due(now: dt.datetime, last: dt.date | None, at: dt.time) -> bool:
    """Mon-Fri, at or after the run time, not yet attempted today (late start/wake still runs)."""
    return now.weekday() < 5 and now.time() >= at and last != now.date()


def cmd_schedule(args: argparse.Namespace) -> int:
    """NFR-02, any OS: stay running, start `daily` Mon-Fri at --at Pakistan time.
    Each run is a fresh process: own log file, fresh config, a crash can't stop the loop."""
    at = dt.time.fromisoformat(args.at)
    print(f"Scheduler on: daily run Mon-Fri {args.at} PKT. Keep this running; Ctrl+C stops it.")
    last = None
    try:
        while True:
            now = dt.datetime.now(PKT)
            if _due(now, last, at):
                last = now.date()
                code = subprocess.run([sys.executable, __file__, "--config", args.config,
                                       "--db", args.db, "daily"]).returncode
                log.info("Scheduled daily run for %s exited %s", last, code)
            time.sleep(30)
    except KeyboardInterrupt:
        return 0


def cmd_evaluate(args: argparse.Namespace) -> int:
    """FR-EVAL-04 / AC-8: logged signals vs what happened, after costs, vs benchmark."""
    cfg = load_config(args.config)
    con = db.connect(args.db)
    ev = tracker.evaluate(con, cfg)
    n = tracker.days_logged(con)
    print(f"Paper tracking: {n} signal days logged (AC-8 needs >= 60). "
          f"Short = 5-day return, long = 20-day; SELL return = drop avoided.\n")
    pct = ["hit_rate", "avg_return", "after_costs", "benchmark", "excess"]
    shown = ev.copy()
    for c in pct:
        if c in shown:
            shown[c] = shown[c].map(lambda x: "n/a" if pd.isna(x) else f"{100 * x:+.2f}%")
    print(shown.fillna("n/a").to_string(index=False))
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
    an = sub.add_parser("analyze", help="signals for the watchlist + dated report")
    an.add_argument("--symbols", nargs="+")
    an.add_argument("--no-news", action="store_true", help="skip news fetch and scoring")
    an.add_argument("--no-macro", action="store_true", help="skip global/macro factor")
    an.add_argument("--no-fundamentals", action="store_true", help="skip PSX screener")
    an.add_argument("--llm", help="news model: provider/model or 'keywords' (overrides settings)")
    an.set_defaults(fn=cmd_analyze)
    sub.add_parser("daily", help="scheduled run: skip if no new bar, backup, Telegram"
                   ).set_defaults(fn=cmd_daily)
    sc = sub.add_parser("schedule", help="keep running; start `daily` Mon-Fri (any OS)")
    sc.add_argument("--at", default="17:30", help="run time, Pakistan time HH:MM")
    sc.set_defaults(fn=cmd_schedule)
    sub.add_parser("evaluate", help="hit rate + return after costs vs KSE-100"
                   ).set_defaults(fn=cmd_evaluate)
    ex = sub.add_parser("export", help="write a DB table to CSV")
    ex.add_argument("table")
    ex.add_argument("--out")
    ex.set_defaults(fn=cmd_export)
    args = p.parse_args(argv)
    setup_logging()
    load_dotenv(".env")  # API keys only live in .env (NFR-06)
    collector = report.WarningCollector()  # warnings go into the report too
    logging.getLogger().addHandler(collector)
    args.warnings = collector.lines
    try:
        return args.fn(args)
    except ValueError as e:
        log.error("%s", e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
