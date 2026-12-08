"""AppTest smoke tests for every dashboard page on a synthetic DB. FR-UI-06, NFR-11."""

import datetime as dt
import shutil
from pathlib import Path

import pytest
import yaml
from streamlit.testing.v1 import AppTest

from psxbot import backtest, db, llm, prices, tracker
from psxbot.config import load_config
from psxbot.signals import Signal
from psxbot.synthetic import make_ohlcv

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["Today", "Stock", "Backtest", "Paper tracking", "Settings"]


@pytest.fixture
def home(tmp_path, monkeypatch):
    shutil.copy(ROOT / "config.yaml", tmp_path / "config.yaml")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(llm, "ollama_models", lambda: ["ollama/qwen3:8b"])
    return tmp_path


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


def _app(page: str) -> AppTest:
    at = AppTest.from_file(str(ROOT / "dashboard.py"), default_timeout=60).run()
    return at.sidebar.radio[0].set_value(page).run()


def _counts() -> dict[str, int]:
    con = db.connect()
    out = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in db.tables(con)}
    out["filled_returns"] = con.execute(
        "SELECT COUNT(*) FROM signals WHERE ret_5d IS NOT NULL").fetchone()[0]
    con.close()
    return out


def test_fr_ui_06_every_page_renders_and_writes_nothing(filled):
    before = _counts()
    for page in PAGES:
        at = _app(page)
        assert not at.exception, page
        assert at.title[0].value == page
    assert _counts() == before


def test_fr_ui_06_every_page_renders_on_empty_db(home):
    for page in PAGES:
        assert not _app(page).exception, page


def test_fr_ui_06_today_shows_reasons_and_size(filled):
    df = _app("Today").dataframe[0].value
    buy = df[df.action == "BUY"].iloc[0]
    assert buy.shares == 666 and buy.reasons == "RSI rising from 35"
    assert list(df.action) == ["BUY", "SELL"]  # BUY first


def test_fr_ui_06_record_my_trade(filled):
    at = _app("Paper tracking")
    at.number_input[0].set_value(0)
    at.button[0].click().run()
    assert at.error and _counts()["user_trades"] == 0  # 0 shares rejected
    at.number_input[0].set_value(100)
    at.number_input[1].set_value(250.5)
    at.button[0].click().run()
    assert not at.exception
    con = db.connect()
    row = con.execute("SELECT symbol, action, shares, price, signal_id FROM user_trades"
                      ).fetchone()
    assert row[:4] == ("MEBL", "BUY", 100, 250.5) and row[4] is not None  # linked to signal


def test_fr_ui_06_settings_page_saves_choice_and_hides_keys(home, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-very-secret")
    at = _app("Settings")
    assert not at.exception
    page = repr([e.value for e in at.main if hasattr(e, "value")]) + repr(at.table)
    assert "sk-very-secret" not in page
    at.selectbox[0].select("keywords").run()
    at.button[0].click().run()
    assert yaml.safe_load((home / "user_settings.yaml").read_text()) == {
        "news_llm": "keywords"}
