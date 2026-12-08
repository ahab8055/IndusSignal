"""Streamlit dashboard, local only (127.0.0.1 via .streamlit/config.toml). FR-UI-06.

Run: uv run streamlit run dashboard.py
Read-only over pipeline output; only writes user_settings.yaml and user_trades.
No "run analysis" button. Never shows API keys.
"""

import datetime as dt
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

from psxbot import backtest, db, llm, prices, technical, tracker
from psxbot.config import load_config

GATE_DAYS = 60  # 3-month paper gate (go-live gate, AC-8)

load_dotenv()
cfg = load_config()
con = db.connect()


def _adjusted(sym: str) -> pd.DataFrame:
    """Adjusted OHLCV from the DB only (no network fetch)."""
    raw = prices._from_db(con, sym, dt.date.today() - dt.timedelta(days=cfg.lookback_days))
    return prices.adjust(raw, [a for a in cfg.corporate_actions if a.symbol == sym])


def today_page() -> None:
    st.title("Today")
    last = con.execute("SELECT MAX(date) FROM signals").fetchone()[0]
    if last is None:
        st.info("No signals yet. Run `main.py daily` (or `analyze`).")
        return
    df = db.read_df(con, "SELECT symbol, horizon, action, confidence, score, price, stop, "
                         "target, shares, reasons FROM signals WHERE date = ?", (last,))
    df["reasons"] = df.reasons.map(lambda r: "; ".join(json.loads(r)) if r else "")
    order = df.action.map({"BUY": 0, "SELL": 1, "HOLD": 2})
    df = df.assign(_o=order, _s=-df.score.abs()).sort_values(["_o", "_s"]).drop(columns=["_o",
                                                                                      "_s"])
    st.caption(f"Signals for {last}. Signals only, no orders. Not financial advice.")
    st.dataframe(df, hide_index=True)


def stock_page() -> None:
    st.title("Stock")
    sym = st.selectbox("Symbol", cfg.watchlist)
    horizon = st.radio("Horizon", ["short", "long"], horizontal=True)
    df = _adjusted(sym)
    if df.empty:
        st.info(f"No prices for {sym} in the DB yet.")
        return
    ind = technical.indicators(df)
    fig = go.Figure(go.Candlestick(x=df.index, open=df.open, high=df.high, low=df.low,
                                   close=df.close, name=sym))
    for col in ("sma50", "sma200"):
        if col in ind:
            fig.add_scatter(x=ind.index, y=ind[col], name=col.upper(), mode="lines")
    sig = db.read_df(con, "SELECT date, action, price, stop, target FROM signals "
                          "WHERE symbol = ? AND horizon = ? AND action != 'HOLD' ORDER BY date",
                     (sym, horizon))
    for act, color, marker in (("BUY", "green", "triangle-up"),
                               ("SELL", "red", "triangle-down")):
        d = sig[sig.action == act]
        fig.add_scatter(x=pd.to_datetime(d.date), y=d.price, mode="markers", name=act,
                        marker={"color": color, "symbol": marker, "size": 12})
    buys = sig[sig.action == "BUY"]
    if not buys.empty:
        b = buys.iloc[-1]
        fig.add_hline(y=b.stop, line_dash="dash", line_color="red",
                      annotation_text=f"stop {b.stop:,.2f} ({b.date})")
        fig.add_hline(y=b.target, line_dash="dash", line_color="green",
                      annotation_text=f"target {b.target:,.2f}")
    fig.update_layout(xaxis_rangeslider_visible=False, height=550)
    st.plotly_chart(fig)

    st.subheader("Recent headlines")
    news = db.read_df(con, "SELECT published_at, source, title, score, link FROM headlines "
                           "WHERE symbol = ? ORDER BY published_at DESC LIMIT 10", (sym,))
    if news.empty:
        st.info("No headlines stored for this symbol.")
    else:
        st.dataframe(news, hide_index=True,
                     column_config={"link": st.column_config.LinkColumn()})


def backtest_page() -> None:
    st.title("Backtest")
    sym = st.selectbox("Symbol", cfg.watchlist)
    df = _adjusted(sym)
    if len(df) < 60:
        st.info(f"Not enough prices for {sym} in the DB to backtest.")
        return
    res = backtest.run(df, cfg)  # pure: recomputed here, nothing saved
    st.caption(f"Technical strategy {res['stats']['start']} → {res['stats']['end']}, "
               "after costs, pre-tax.")
    st.line_chart(pd.DataFrame({"strategy": res["equity"], "buy and hold": res["bh_equity"]}))
    s, bh = res["stats"], res["buy_and_hold"]
    st.table(pd.DataFrame({"strategy": [s["total_return"], s["cagr"], s["max_drawdown"]],
                           "buy and hold": [bh["total_return"], bh["cagr"], bh["max_drawdown"]]},
                          index=["total return %", "CAGR %", "max drawdown %"])
             .mul(100).round(2))
    c = st.columns(3)
    c[0].metric("Trades", s["trades"])
    c[1].metric("Win rate", f"{100 * s['win_rate']:.1f}%")
    c[2].metric("Costs paid", f"Rs {s['total_costs']:,.0f}")

    st.subheader("Saved runs (main.py backtest)")
    runs = db.read_df(con, "SELECT run_at, stats, costs_version FROM backtest_runs "
                           "WHERE symbol = ? ORDER BY run_at DESC", (sym,))
    if runs.empty:
        st.info("No saved runs for this symbol.")
        return
    flat = pd.json_normalize(runs.stats.map(json.loads).tolist())
    st.dataframe(pd.concat([runs.drop(columns="stats"), flat], axis=1), hide_index=True)


def tracking_page() -> None:
    st.title("Paper tracking")
    days = tracker.days_logged(con)
    st.metric("Trading days logged", f"{days} of {GATE_DAYS}")
    st.progress(min(days / GATE_DAYS, 1.0))
    ev = tracker.evaluate(con, cfg, fill=False)
    st.subheader("Hit rate and returns vs benchmark (after costs)")
    st.dataframe(ev, hide_index=True)

    sig = db.read_df(con, "SELECT date, horizon, action, ret_5d, ret_20d FROM signals "
                          "WHERE action != 'HOLD'")
    curves = {}
    for h, col in (("short", "ret_5d"), ("long", "ret_20d")):
        d = sig[(sig.horizon == h) & sig[col].notna()].sort_values("date")
        if not d.empty:
            hit = (d[col] > 0).where(d.action == "BUY", d[col] < 0)
            curves[h] = hit.groupby(pd.to_datetime(d.date)).sum().cumsum() / \
                hit.groupby(pd.to_datetime(d.date)).size().cumsum()
    st.subheader("Cumulative hit rate")
    if curves:
        st.line_chart(pd.DataFrame(curves))
    else:
        st.info("No realised returns yet (short needs 5 bars, long 20).")

    st.subheader("Record my trade")
    with st.form("trade", clear_on_submit=True):
        sym = st.selectbox("Symbol", cfg.watchlist)
        date = st.date_input("Date", dt.date.today())
        act = st.radio("Action", ["BUY", "SELL"], horizontal=True)
        shares = st.number_input("Shares", min_value=0, step=1)
        price = st.number_input("Price (Rs)", min_value=0.0, step=0.01)
        note = st.text_input("Note")
        if st.form_submit_button("Save trade"):
            if shares <= 0 or price <= 0:
                st.error("Shares and price must be above 0.")
            else:
                sid = con.execute("SELECT id FROM signals WHERE symbol = ? AND date <= ? "
                                  "AND action = ? ORDER BY date DESC LIMIT 1",
                                  (sym, date.isoformat(), act)).fetchone()
                with con:
                    con.execute("INSERT INTO user_trades (signal_id, date, symbol, action, "
                                "shares, price, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (sid[0] if sid else None, date.isoformat(), sym, act,
                                 int(shares), float(price), note or None))
                st.success(f"Saved {act} {int(shares)} {sym} @ {price:,.2f}.")
    trades = db.read_df(con, "SELECT date, symbol, action, shares, price, signal_id, note "
                             "FROM user_trades ORDER BY date DESC, id DESC")
    st.dataframe(trades, hide_index=True)


def settings_page() -> None:
    st.title("Settings")
    st.subheader("News scoring model")
    options = llm.choices(cfg)
    if cfg.news_llm not in options:  # e.g. an Ollama model not pulled yet
        options.insert(0, cfg.news_llm)
    pick = st.selectbox("Provider / model", options, index=options.index(cfg.news_llm))
    if st.button("Save"):
        llm.save_choice(pick)
        st.success(f"Saved {pick} to user_settings.yaml. `--llm` on the CLI still overrides it.")

    st.subheader("API keys (.env)")
    st.table(pd.DataFrame([{"provider": p, "key": "set" if ok else "not set"}
                           for p, ok in llm.key_status().items()]))
    st.caption("Keys are read from .env only; this page never shows or accepts them.")

    st.subheader("LLM spend this month")
    spent, cap = llm.month_spend(con, dt.date.today()), cfg.llm_monthly_cap_usd
    st.metric("Paid providers", f"${spent:.2f} of ${cap:.2f}")
    st.progress(min(spent / cap, 1.0) if cap else 1.0)
    st.caption("Ollama is free and counts $0. At the cap, news falls back to keywords.")


PAGES = {"Today": today_page, "Stock": stock_page, "Backtest": backtest_page,
         "Paper tracking": tracking_page, "Settings": settings_page}
PAGES[st.sidebar.radio("Page", list(PAGES))]()
