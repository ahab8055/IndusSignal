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
    monkeypatch.setattr(prices, "get_index", no_network)  # failure only warns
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


def _offline(monkeypatch, tmp_path):
    from psxbot import ml_model
    from psxbot.synthetic import make_ohlcv

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(prices, "get_watchlist_prices",
                        lambda con, syms, *a, **k: ({s: make_ohlcv(s, 300, end=END)
                                                     for s in syms[:2]}, []))
    monkeypatch.setattr(prices, "get_index", lambda *a, **k: None)
    monkeypatch.setattr(ml_model, "load_or_train", lambda *a, **k: {"edge": False})
    monkeypatch.setattr(main.fundamentals.psxdata, "screener", _boom)
    monkeypatch.setattr(main.news, "collect", lambda *a, **k: False)
    monkeypatch.setattr(main.macro, "changes", lambda *a, **k: {})
    sent = []
    monkeypatch.setattr(main.alerts, "send", lambda text: sent.append(text) or True)
    return sent


END = __import__("datetime").date(2026, 12, 4)


def _boom(*a, **k):
    raise ConnectionError("offline")


def _daily(tmp_path):
    return main.main(["--config", str(ROOT / "config.yaml"), "--db", str(tmp_path / "x.db"),
                      "daily"])


def test_nfr02_daily_runs_backs_up_and_skips_without_new_bar(monkeypatch, tmp_path):
    sent = _offline(monkeypatch, tmp_path)
    assert _daily(tmp_path) == 0
    assert len(sent) == 1 and "PSX signals 2026-12-04" in sent[0]
    assert list((tmp_path / "backups").glob("psxbot_*.db"))
    con = db.connect(tmp_path / "x.db")
    assert {r[0] for r in con.execute("SELECT DISTINCT date FROM signals")} == {"2026-12-04"}
    con.close()
    assert _daily(tmp_path) == 0  # same bar again: weekend / holiday
    assert len(sent) == 1  # no second summary
    log_text = next((tmp_path / "logs").glob("run_*.log")).read_text()
    assert "skipped: no new bar" in log_text


def test_fr_ui_07_partial_on_demand_log_does_not_skip_daily(monkeypatch, tmp_path):
    sent = _offline(monkeypatch, tmp_path)
    assert _daily(tmp_path) == 0
    con = db.connect(tmp_path / "x.db")
    sym = con.execute("SELECT symbol FROM signals LIMIT 1").fetchone()[0]
    with con:  # as if only some stocks were analysed on demand for this bar
        con.execute("DELETE FROM signals WHERE symbol != ?", (sym,))
    con.close()
    assert _daily(tmp_path) == 0
    assert len(sent) == 2  # ran again instead of skipping


def test_fr_ui_05_daily_failure_sends_alert(monkeypatch, tmp_path):
    sent = _offline(monkeypatch, tmp_path)
    monkeypatch.setattr(main, "_run", lambda *a, **k: (_ for _ in ()).throw(
        RuntimeError("psx down")))
    assert _daily(tmp_path) == 1
    assert len(sent) == 1 and "FAILED" in sent[0] and "psx down" in sent[0]


def test_fr_eval_04_evaluate_command(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert main.main(["--config", str(ROOT / "config.yaml"), "--db", str(tmp_path / "x.db"),
                      "evaluate"]) == 0
    assert "AC-8 needs >= 60" in capsys.readouterr().out


def test_setup_logging_prunes_after_90_days(tmp_path):
    import datetime as dt
    old = tmp_path / f"run_{dt.date.today() - dt.timedelta(days=91)}.log"
    recent = tmp_path / f"run_{dt.date.today() - dt.timedelta(days=10)}.log"
    old.write_text("x")
    recent.write_text("x")
    main.setup_logging(tmp_path)
    assert not old.exists() and recent.exists()


def test_nfr_02_schedule_due_only_on_weekdays_after_time_once_a_day():
    import datetime as dt
    at = dt.time(17, 30)
    mon = dt.datetime(2026, 12, 7, 17, 30, tzinfo=main.PKT)  # a Monday
    assert main._due(mon, None, at)
    assert main._due(mon.replace(hour=23), None, at)  # late start / wake from sleep
    assert not main._due(mon.replace(hour=17, minute=29), None, at)
    assert not main._due(mon, mon.date(), at)  # already attempted today
    assert not main._due(mon.replace(day=12), None, at)  # Saturday
    assert main._due(mon.replace(day=8), mon.date(), at)  # next day runs again
