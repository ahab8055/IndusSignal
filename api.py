"""Local JSON API + static web app (web/dist). FR-UI-06, FR-UI-07, FR-TECH-05, FR-SIG-07.

Run: uv run uvicorn api:app --host 127.0.0.1 --port 8000
Local only, no login: never bind beyond 127.0.0.1. Writes only user_settings.yaml,
user_trades and, through POST /api/analyze, what `main.py analyze` writes.
Signals only: nothing here places an order. Never returns API key values.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import logging
import re
import threading
from contextlib import closing
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi import Path as PathParam
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import main
from psxbot import backtest, db, fundamentals, llm, prices, report, signals, technical, tracker
from psxbot.config import Config, load_config, save_user_settings

GATE_DAYS = 60  # 3-month paper gate (go-live gate, AC-8)
MAX_ANALYZE = 10
CONFIG, DB = "config.yaml", "data/psxbot.db"
SYMBOL_RE = r"^[A-Z0-9]{1,12}$"
DIST = Path(__file__).resolve().parent / "web" / "dist"

load_dotenv()
app = FastAPI(title="IndusSignal", docs_url=None, redoc_url=None)
# No login, so a web page must not reach this API through a hostname it controls (DNS rebinding).
# No CORS headers either: other origins cannot send the JSON writes below.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

Sym = Annotated[str, PathParam(pattern=SYMBOL_RE)]
_run_lock = threading.Lock()
_screener: list[dict] | None = None


def _con():
    return closing(db.connect(DB))


def _records(df: pd.DataFrame) -> list[dict]:
    """Frame -> JSON-safe rows (NaN -> null)."""
    return json.loads(df.to_json(orient="records", date_format="iso"))


def _symbols(cfg: Config) -> list[dict]:
    """All PSX symbols from the screener, cached; watchlist only while the screener is down."""
    global _screener
    if _screener is None:
        scr = fundamentals.fetch_screener()
        if not scr.empty:
            _screener = [{"symbol": str(s)} for s in sorted(scr.symbol.dropna().astype(str))
                         if re.fullmatch(SYMBOL_RE, s)]
    known = {r["symbol"] for r in _screener or []}
    return (_screener or []) + [{"symbol": s} for s in cfg.watchlist if s not in known]


def _check_known(symbols: list[str], cfg: Config) -> list[str]:
    known = {r["symbol"] for r in _symbols(cfg)}
    if bad := [s for s in symbols if s not in known]:
        raise HTTPException(422, f"Unknown PSX symbol: {', '.join(bad)}")
    return list(dict.fromkeys(symbols))


def _adjusted(con, cfg: Config, sym: str) -> pd.DataFrame:
    """Adjusted OHLCV from the DB only (no network fetch)."""
    raw = prices._from_db(con, sym, dt.date.today() - dt.timedelta(days=cfg.lookback_days))
    return prices.adjust(raw, [a for a in cfg.corporate_actions if a.symbol == sym])


def _signal_rows(df: pd.DataFrame) -> list[dict]:
    rows = _records(df)
    for r in rows:
        r["reasons"] = json.loads(r["reasons"]) if r.get("reasons") else []
        r["factor_scores"] = json.loads(r["factor_scores"]) if r.get("factor_scores") else {}
    return rows


SIGNAL_COLS = ("date, symbol, horizon, action, confidence, score, price, stop, target, shares, "
               "reasons, factor_scores")


@app.get("/api/symbols")
def symbols() -> dict:
    cfg = load_config(CONFIG)
    return {"symbols": _symbols(cfg), "watchlist": cfg.watchlist}


class WatchlistBody(BaseModel):
    symbols: list[Annotated[str, Field(pattern=SYMBOL_RE)]] = Field(min_length=1, max_length=50)


@app.put("/api/watchlist")
def put_watchlist(body: WatchlistBody) -> dict:
    """FR-UI-07: saved to user_settings.yaml; the next daily run uses it."""
    syms = _check_known(body.symbols, load_config(CONFIG))
    save_user_settings({"watchlist": syms})
    return {"watchlist": syms}


@app.get("/api/signals/today")
def today() -> dict:
    with _con() as con:
        last = con.execute("SELECT MAX(date) FROM signals").fetchone()[0]
        if last is None:
            return {"date": None, "signals": []}
        df = db.read_df(con, f"SELECT {SIGNAL_COLS} FROM signals WHERE date = ?", (last,))
    order = df.action.map({"BUY": 0, "SELL": 1, "HOLD": 2})
    df = df.assign(_o=order, _s=-df.score.abs()).sort_values(["_o", "_s"]).drop(
        columns=["_o", "_s"])
    return {"date": last, "signals": _signal_rows(df)}


@app.get("/api/stocks/{sym}")
def stock(sym: Sym, horizon: Literal["short", "long"] = "short") -> dict:
    """Chart data, latest signal, buy/sell pressure (FR-TECH-05), exit plan (FR-SIG-07)."""
    cfg = load_config(CONFIG)
    with _con() as con:
        df = _adjusted(con, cfg, sym)
        sig = _signal_rows(db.read_df(
            con, f"SELECT {SIGNAL_COLS} FROM signals WHERE symbol = ? AND horizon = ? "
                 "ORDER BY date", (sym, horizon)))
        news = db.read_df(con, "SELECT published_at, source, title, score, link FROM headlines "
                               "WHERE symbol = ? ORDER BY published_at DESC LIMIT 10", (sym,))
    out = {"symbol": sym, "horizon": horizon, "in_watchlist": sym in cfg.watchlist,
           "candles": [], "markers": [s for s in sig if s["action"] != "HOLD"],
           "signal": sig[-1] if sig else None, "pressure": None, "plan": None,
           "headlines": _records(news)}
    if df.empty:
        return out
    ind = technical.indicators(df)
    cols = ["open", "high", "low", "close", "volume", "sma50", "sma200"]
    out["candles"] = _records(ind[cols].assign(time=ind.index.strftime("%Y-%m-%d")))
    out["pressure"] = technical.pressure(df)
    if sig:
        trades = backtest.run(df, cfg)["trades"] if horizon == "short" and len(df) >= 60 else None
        out["plan"] = signals.plan(sig[-1], ind.iloc[-1], cfg.thresholds, trades,
                                   cfg.weights[horizon])
    return out


class AnalyzeBody(BaseModel):
    symbols: list[Annotated[str, Field(pattern=SYMBOL_RE)]] | None = Field(
        default=None, min_length=1, max_length=MAX_ANALYZE)  # None = whole watchlist


@app.post("/api/analyze")
def analyze(body: AnalyzeBody) -> dict:
    """FR-UI-07: run the live pipeline now for the picked stocks. One run at a time."""
    cfg = load_config(CONFIG)
    syms = _check_known(body.symbols, cfg) if body.symbols else cfg.watchlist
    if not _run_lock.acquire(blocking=False):
        raise HTTPException(409, "An analysis is already running. Try again when it ends.")
    collector = report.WarningCollector()  # warnings go into the report, as on the CLI
    logging.getLogger().addHandler(collector)
    try:
        args = argparse.Namespace(config=CONFIG, db=DB, warnings=collector.lines)
        con, bar, sigs, _ = main._live(args, symbols=syms, allow_train=False)
        con.close()
    except (RuntimeError, ValueError) as e:  # no price data, bad model choice
        raise HTTPException(502, str(e)) from e
    finally:
        logging.getLogger().removeHandler(collector)
        _run_lock.release()
    return {"date": bar.isoformat(), "warnings": collector.lines,
            "signals": [dataclasses.asdict(s) for s in sigs]}


@app.get("/api/backtest/{sym}")
def backtest_stock(sym: Sym) -> dict:
    cfg = load_config(CONFIG)
    with _con() as con:
        df = _adjusted(con, cfg, sym)
        runs = db.read_df(con, "SELECT run_at, stats, costs_version FROM backtest_runs "
                               "WHERE symbol = ? ORDER BY run_at DESC", (sym,))
    saved = [r | {"stats": json.loads(r["stats"])} for r in _records(runs)]
    if len(df) < 60:
        return {"symbol": sym, "enough": False, "saved_runs": saved}
    res = backtest.run(df, cfg)  # pure: recomputed here, nothing saved
    eq = pd.DataFrame({"time": res["equity"].index.strftime("%Y-%m-%d"),
                       "strategy": res["equity"].to_numpy(),
                       "buy_and_hold": res["bh_equity"].to_numpy()})
    return {"symbol": sym, "enough": True, "stats": res["stats"],
            "buy_and_hold": res["buy_and_hold"], "equity": _records(eq), "saved_runs": saved}


@app.get("/api/tracking")
def tracking() -> dict:
    cfg = load_config(CONFIG)
    with _con() as con:
        curve = tracker.hit_curve(con)
        return {"days": tracker.days_logged(con), "gate": GATE_DAYS,
                "evaluation": _records(tracker.evaluate(con, cfg, fill=False)),  # read-only
                "hit_curve": _records(curve.assign(time=curve.index))}


class TradeBody(BaseModel):
    symbol: str = Field(pattern=SYMBOL_RE)
    date: dt.date
    action: Literal["BUY", "SELL"]
    shares: int = Field(gt=0)
    price: float = Field(gt=0)
    note: str | None = Field(default=None, max_length=200)


@app.get("/api/trades")
def trades() -> dict:
    with _con() as con:
        return {"trades": _records(db.read_df(
            con, "SELECT id, date, symbol, action, shares, price, signal_id, note "
                 "FROM user_trades ORDER BY date DESC, id DESC"))}


@app.post("/api/trades")
def add_trade(t: TradeBody) -> dict:
    """Record a trade the user made at the broker. A note only: no order is sent anywhere."""
    with _con() as con, con:
        sid = con.execute("SELECT id FROM signals WHERE symbol = ? AND date <= ? AND action = ? "
                          "ORDER BY date DESC LIMIT 1",
                          (t.symbol, t.date.isoformat(), t.action)).fetchone()
        con.execute("INSERT INTO user_trades (signal_id, date, symbol, action, shares, price, "
                    "note) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (sid[0] if sid else None, t.date.isoformat(), t.symbol, t.action, t.shares,
                     t.price, t.note or None))
    return {"saved": True, "signal_id": sid[0] if sid else None}


@app.get("/api/settings")
def settings() -> dict:
    cfg = load_config(CONFIG)
    options = llm.choices(cfg)
    if cfg.news_llm not in options:  # e.g. an Ollama model not pulled yet
        options.insert(0, cfg.news_llm)
    with _con() as con:
        spent = llm.month_spend(con, dt.date.today())
    return {"news_llm": cfg.news_llm, "options": options, "keys": llm.key_status(),
            "spend_usd": spent, "cap_usd": cfg.llm_monthly_cap_usd, "watchlist": cfg.watchlist}


class LlmBody(BaseModel):
    choice: str = Field(max_length=100)


@app.put("/api/settings/news-llm")
def put_news_llm(body: LlmBody) -> dict:
    try:
        llm.save_choice(body.choice)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return {"news_llm": body.choice}


if DIST.is_dir():  # built by `npm run build` in web/; routes above win
    app.mount("/", StaticFiles(directory=DIST, html=True), name="web")
