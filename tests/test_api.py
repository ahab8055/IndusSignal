"""API tests on a synthetic DB. FR-UI-06, FR-UI-07, FR-TECH-05, FR-SIG-07, NFR-11."""

import datetime as dt
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml
from fastapi.testclient import TestClient

import api
from psxbot import backtest, db, llm, prices, tracker
from psxbot.config import load_config
from psxbot.signals import Signal
from psxbot.synthetic import make_ohlcv

ROOT = Path(__file__).resolve().parent.parent
GETS = ["/api/symbols", "/api/signals/today", "/api/stocks/MEBL", "/api/stocks/MEBL?horizon=long",
        "/api/stocks/NOPE", "/api/backtest/MEBL", "/api/backtest/NOPE", "/api/tracking",
        "/api/trades", "/api/settings"]
TRADE = {"symbol": "MEBL", "date": dt.date.today().isoformat(), "action": "BUY",
         "shares": 100, "price": 250.5}


@pytest.fixture
def home(tmp_path, monkeypatch):
    shutil.copy(ROOT / "config.yaml", tmp_path / "config.yaml")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(llm, "ollama_models", lambda: ["ollama/qwen3:8b"])
    monkeypatch.setattr(api, "_screener", None)
    monkeypatch.setattr(api.fundamentals, "fetch_screener", lambda: pd.DataFrame(
        {"symbol": ["MEBL", "LUCK", "FFC"]}))
    return tmp_path


@pytest.fixture
def client(home):
    return TestClient(api.app, base_url="http://127.0.0.1")


@pytest.fixture
def filled(home):
    """Synthetic MEBL prices, signals with realised returns, a headline, a saved backtest."""
    cfg = load_config()
    con = db.connect()
    today = dt.date.today()
    df = make_ohlcv("MEBL", 300, end=today)
    prices._store(con, "MEBL", df, "synthetic", today)
    for i in (200, 250, 299):
        p = float(df.close.iloc[i])
        tracker.log(con, [
            Signal("MEBL", "short", "BUY", 0.5, "High", p, p * 0.9, p * 1.2, 666,
                   reasons=["RSI rising from 35"]),
            Signal("MEBL", "long", "SELL", -0.4, "Medium", p)], df.index[i].date(), None, None)
    tracker.fill_returns(con, cfg)
    con.execute("INSERT INTO headlines (fetched_at, published_at, title, link, symbol, score) "
                "VALUES (?, ?, 'MEBL profit up', 'http://x', 'MEBL', 0.6)",
                (today.isoformat(), today.isoformat()))
    con.commit()
    backtest.save_run(con, "MEBL", backtest.run(df, cfg), cfg)
    con.close()
    return home


def _counts() -> dict[str, int]:
    con = db.connect()
    out = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in db.tables(con)}
    out["filled_returns"] = con.execute(
        "SELECT COUNT(*) FROM signals WHERE ret_5d IS NOT NULL").fetchone()[0]
    con.close()
    return out


def test_fr_ui_06_every_get_works_and_writes_nothing(filled, client):
    before = _counts()
    for url in GETS:
        assert client.get(url).status_code == 200, url
    assert _counts() == before
    assert not (filled / "user_settings.yaml").exists()


def test_fr_ui_06_every_get_works_on_empty_db(client):
    for url in GETS:
        assert client.get(url).status_code == 200, url


def test_fr_ui_06_today_buy_first_with_reasons_and_size(filled, client):
    sigs = client.get("/api/signals/today").json()["signals"]
    assert [s["action"] for s in sigs] == ["BUY", "SELL"]
    assert sigs[0]["shares"] == 666 and sigs[0]["reasons"] == ["RSI rising from 35"]


def test_stock_has_chart_pressure_and_plan(filled, client):
    s = client.get("/api/stocks/MEBL").json()
    assert len(s["candles"]) == 300 and s["candles"][0]["sma200"] is None  # NaN -> null
    assert len(s["markers"]) == 3 and s["in_watchlist"] and s["headlines"][0]["score"] == 0.6
    assert s["pressure"]["buy_pct"] + s["pressure"]["sell_pct"] == pytest.approx(1)  # FR-TECH-05
    plan = s["plan"]  # FR-SIG-07: levels are the stored signal's
    assert any(f"{s['signal']['target']:,.2f}" in line for line in plan["sell_when"])
    assert any(f"{s['signal']['stop']:,.2f}" in line for line in plan["sell_when"])
    long_ = client.get("/api/stocks/MEBL?horizon=long").json()
    assert long_["plan"]["action"] == "SELL" and long_["plan"]["typical"] is None
    empty = client.get("/api/stocks/LUCK").json()
    assert empty["candles"] == [] and empty["plan"] is None and empty["pressure"] is None


def test_backtest_and_tracking_shapes(filled, client):
    bt = client.get("/api/backtest/MEBL").json()
    assert bt["enough"] and len(bt["equity"]) == 300 and len(bt["saved_runs"]) == 1
    assert "win_rate" in bt["stats"] and "strategy" in bt["saved_runs"][0]["stats"]
    assert client.get("/api/backtest/LUCK").json()["enough"] is False
    tr = client.get("/api/tracking").json()
    assert tr["days"] == 3 and tr["gate"] == 60 and len(tr["evaluation"]) == 4
    assert tr["hit_curve"] and "short" in tr["hit_curve"][0]


def test_fr_ui_06_record_my_trade(filled, client):
    for bad in ({"shares": 0}, {"price": 0}, {"action": "SHORT"}, {"symbol": "x; DROP"}):
        assert client.post("/api/trades", json=TRADE | bad).status_code == 422
    assert _counts()["user_trades"] == 0
    r = client.post("/api/trades", json=TRADE)
    assert r.status_code == 200 and r.json()["signal_id"] is not None  # linked to signal
    t = client.get("/api/trades").json()["trades"][0]
    assert (t["symbol"], t["action"], t["shares"], t["price"]) == ("MEBL", "BUY", 100, 250.5)


def test_fr_ui_07_watchlist_saved_to_user_settings(home, client):
    assert [s["symbol"] for s in client.get("/api/symbols").json()["symbols"]][:2] == [
        "FFC", "LUCK"]  # screener list, plus watchlist names it lacks
    r = client.put("/api/watchlist", json={"symbols": ["MEBL", "FFC", "FFC"]})
    assert r.json() == {"watchlist": ["MEBL", "FFC"]}
    assert yaml.safe_load((home / "user_settings.yaml").read_text()) == {
        "watchlist": ["MEBL", "FFC"]}
    assert client.get("/api/settings").json()["watchlist"] == ["MEBL", "FFC"]
    for bad in (["ZZZZ"], ["../etc"], []):
        assert client.put("/api/watchlist", json={"symbols": bad}).status_code == 422


def test_fr_ui_07_analyze_runs_pipeline_once_at_a_time(home, client, monkeypatch):
    calls = []

    def fake_live(args, *, symbols, allow_train):
        calls.append((symbols, allow_train, args.config, args.db))
        return db.connect(), dt.date(2026, 12, 4), [
            Signal(symbols[0], "short", "BUY", 0.5, "High", 300.0, 288.0, 324.0, 666)], None

    monkeypatch.setattr(api.main, "_live", fake_live)
    r = client.post("/api/analyze", json={"symbols": ["FFC"]})
    assert r.status_code == 200 and r.json()["date"] == "2026-12-04"
    assert r.json()["signals"][0]["symbol"] == "FFC" and r.json()["signals"][0]["shares"] == 666
    assert calls == [(["FFC"], False, "config.yaml", "data/psxbot.db")]  # never trains
    client.post("/api/analyze", json={})
    assert calls[1][0] == load_config().watchlist  # no symbols = watchlist
    assert client.post("/api/analyze", json={"symbols": ["ZZZZ"]}).status_code == 422
    assert client.post("/api/analyze", json={"symbols": ["FFC"] * 11}).status_code == 422

    api._run_lock.acquire()
    try:
        assert client.post("/api/analyze", json={"symbols": ["FFC"]}).status_code == 409
    finally:
        api._run_lock.release()
    monkeypatch.setattr(api.main, "_live", lambda *a, **k: (_ for _ in ()).throw(
        RuntimeError("No price data for any stock (FFC)")))
    assert client.post("/api/analyze", json={"symbols": ["FFC"]}).status_code == 502
    assert api._run_lock.acquire(blocking=False)  # released after a failed run
    api._run_lock.release()
    assert len(calls) == 2


def test_settings_saves_choice_and_hides_keys(home, client, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-very-secret")
    r = client.get("/api/settings")
    assert r.json()["keys"]["anthropic"] is True and "sk-very-secret" not in r.text
    assert client.put("/api/settings/news-llm", json={"choice": "keywords"}).status_code == 200
    assert yaml.safe_load((home / "user_settings.yaml").read_text()) == {"news_llm": "keywords"}
    assert client.put("/api/settings/news-llm", json={"choice": "nonsense"}).status_code == 422


def test_other_sites_cannot_use_the_api(home):
    """No login: reject foreign Host (DNS rebinding) and non-JSON writes (cross-site forms)."""
    assert TestClient(api.app, base_url="http://evil.test").get("/api/settings").status_code == 400
    c = TestClient(api.app, base_url="http://127.0.0.1")
    r = c.post("/api/trades", content=__import__("json").dumps(TRADE),
               headers={"Content-Type": "text/plain"})
    assert r.status_code == 422 and _counts()["user_trades"] == 0
    assert "access-control-allow-origin" not in c.get(
        "/api/settings", headers={"Origin": "http://evil.test"}).headers
