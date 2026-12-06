"""Tests for reports. FR-UI-02..04, NFR-07, NFR-10, NFR-12."""

import datetime as dt

from psxbot import report
from psxbot.signals import Signal


def ctx():
    return {"title": "PSX signals 2026-12-06", "date": dt.date(2026, 12, 6),
            "signals": [Signal("LUCK", "short", "BUY", 0.5, "High", 300.0, 288.0, 324.0, 666,
                               {"technical": 0.5}, ["Price above SMA50"]),
                        Signal("MEBL", "short", "HOLD", 0.1, "Low", 500.0)],
            "headlines": {"LUCK": [{"title": "<script>alert(1)</script> | pipe", "score": 0.5,
                                    "scope": "company", "source": "x"}]},
            "ml": {"reason": "walk-forward 55% vs baseline 66%: no edge", "version": "ml_x"},
            "warnings": ["Manual macro inputs stale"], "config_hash": "abc123",
            "news_model": "keywords", "data_dates": {"LUCK": dt.date(2026, 12, 5)}}


def test_fr_ui_03_04_report_written_with_disclaimer(tmp_path):
    md, ht = report.write(ctx(), tmp_path)
    assert md.name == "2026-12-06.md" and ht.name == "2026-12-06.html"
    for text in (md.read_text(), ht.read_text()):
        assert report.DISCLAIMER in text and report.UNPROVEN in text
        assert "abc123" in text and "ml_x" in text and "666" in text
        assert "baseline 66%" in text and "stale" in text and "Price above SMA50" in text


def test_nfr07_headline_html_escaped(tmp_path):
    _, ht = report.write(ctx(), tmp_path)
    page = ht.read_text()
    assert "<script>" not in page and "&lt;script&gt;" in page
    md = report.to_markdown(report.blocks(ctx()))
    assert "\\| pipe" in md  # table not broken by a pipe in the headline


def test_fr_ui_02_terminal_table():
    t = report.table(ctx()["signals"])
    assert "LUCK" in t and "BUY" in t and "666" in t


def test_warning_collector():
    import logging
    wc = report.WarningCollector()
    lg = logging.getLogger("t")
    lg.addHandler(wc)
    lg.warning("feed down")
    lg.info("quiet")
    assert wc.lines == ["feed down"]
