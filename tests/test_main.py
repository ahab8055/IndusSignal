"""Tests for the CLI. FR-UI-01, FR-DATA-05, FR-EVAL-03."""

from pathlib import Path

import pandas as pd
import pytest

import main
from psxbot import db, prices

ROOT = Path(__file__).resolve().parent.parent


def test_fr_data_05_demo_runs_offline(monkeypatch, tmp_path, capsys):
    def no_network(*a, **k):
        raise AssertionError("demo must not touch the network")

    monkeypatch.setattr(prices.psxdata, "stocks", no_network)
    monkeypatch.chdir(tmp_path)
    assert main.main(["--config", str(ROOT / "config.yaml"), "demo"]) == 0
    out = capsys.readouterr().out
    assert "DEMO" in out and "MEBL" in out
    # AC-1: full report written offline
    md = next((tmp_path / "reports").glob("demo_*.md")).read_text()
    assert "Not financial advice" in md and "DEMO" in md
    assert list((tmp_path / "reports").glob("demo_*.html"))
    assert list((tmp_path / "logs").glob("run_*.log"))


def test_fr_eval_03_export_command(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    con = db.connect(tmp_path / "x.db")
    db.upsert_df(con, "prices", pd.DataFrame({"symbol": ["A"], "date": ["2026-01-01"],
                 "close": [1.0], "source": "t", "fetched_at": "2026-01-01"}), ["symbol", "date"])
    con.close()
    out = tmp_path / "p.csv"
    assert main.main(["--db", str(tmp_path / "x.db"), "export", "prices", "--out", str(out)]) == 0
    assert pd.read_csv(out).symbol.tolist() == ["A"]


@pytest.mark.parametrize("table", ["nope", "prices; DROP TABLE prices"])
def test_export_unknown_table_exits_2(tmp_path, monkeypatch, table):
    monkeypatch.chdir(tmp_path)
    assert main.main(["--db", str(tmp_path / "x.db"), "export", table]) == 2


def test_fr_eval_02_backtest_command(monkeypatch, tmp_path, capsys):
    from psxbot.synthetic import make_ohlcv
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(prices, "get_prices", lambda *a, **k: make_ohlcv("LUCK", 500))
    rc = main.main(["--config", str(ROOT / "config.yaml"), "--db", str(tmp_path / "x.db"),
                    "backtest", "luck"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "buy_and_hold" in out and "costs paid" in out


def test_fr_ml_04_train_command_reports_accuracy_vs_baseline(monkeypatch, tmp_path, capsys):
    from psxbot.synthetic import make_ohlcv
    monkeypatch.chdir(tmp_path)
    frames = {s: make_ohlcv(s, 450) for s in ("LUCK", "OGDC")}
    monkeypatch.setattr(prices, "get_watchlist_prices", lambda *a, **k: (frames, {}))
    rc = main.main(["--config", str(ROOT / "config.yaml"), "--db", str(tmp_path / "x.db"),
                    "train"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "baseline" in out and "LUCK" in out
    assert list((tmp_path / "models").glob("ml_*.joblib"))


def test_analyze_no_news_no_macro_offline(monkeypatch, tmp_path, capsys):
    from psxbot import macro, ml_model, news
    from psxbot.synthetic import make_ohlcv

    def no_network(*a, **k):
        raise AssertionError("must not touch the network")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(prices, "get_watchlist_prices",
                        lambda con, syms, *a, **k: ({s: make_ohlcv(s, 300) for s in syms}, []))
    monkeypatch.setattr(ml_model, "load_or_train", lambda *a, **k: {"edge": False})
    monkeypatch.setattr(news, "collect", no_network)
    monkeypatch.setattr(macro, "changes", no_network)
    rc = main.main(["--config", str(ROOT / "config.yaml"), "--db", str(tmp_path / "x.db"),
                    "analyze", "--symbols", "luck", "mebl", "--no-news", "--no-macro",
                    "--no-fundamentals"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "LUCK" in out and "MEBL" in out and "no orders" in out
    assert list((tmp_path / "reports").glob("20*.html"))
    con = db.connect(tmp_path / "x.db")
    assert con.execute("SELECT COUNT(*) FROM signals").fetchone()[0] == 4  # 2 stocks x 2


def test_analyze_bad_llm_exits_2(monkeypatch, tmp_path):
    from psxbot import ml_model
    from psxbot.synthetic import make_ohlcv

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(prices, "get_watchlist_prices",
                        lambda con, syms, *a, **k: ({s: make_ohlcv(s, 300) for s in syms}, []))
    monkeypatch.setattr(ml_model, "load_or_train", lambda *a, **k: {"edge": False})
    assert main.main(["--config", str(ROOT / "config.yaml"), "--db", str(tmp_path / "x.db"),
                      "analyze", "--llm", "bogus/x", "--no-macro"]) == 2
