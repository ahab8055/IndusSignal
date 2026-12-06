"""Tests for Telegram alerts. FR-UI-05."""

from psxbot import alerts
from psxbot.signals import Signal


def test_no_token_skips_without_http(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    calls = []
    assert alerts.send("hi", post=lambda u, p: calls.append(p)) is False
    assert calls == []


def test_payload_plain_text():
    calls = []
    assert alerts.send("hi <b>", "TOKEN", "42", post=lambda u, p: calls.append((u, p))) is True
    url, payload = calls[0]
    assert url.endswith("/botTOKEN/sendMessage")
    assert payload == {"chat_id": "42", "text": "hi <b>"}  # no parse_mode


def test_http_error_returns_false_and_hides_token(caplog):
    def boom(url, payload):
        raise OSError(f"failed {url}")

    assert alerts.send("hi", "SECRET123", "42", post=boom) is False
    assert "SECRET123" not in caplog.text


def test_summary_and_failure_text():
    sigs = [Signal("LUCK", "short", "BUY", 0.5, "High", 300.0, 288.0, 324.0, 666),
            Signal("SYS", "long", "SELL", -0.5, "High", 100.0),
            Signal("MEBL", "short", "HOLD", 0.0, "Low", 500.0)]
    text = alerts.summary(sigs, "2026-12-04", "reports/2026-12-04.md", 2)
    assert "BUY LUCK (short, High) 666 sh, stop 288.00" in text
    assert "SELL SYS" in text and "MEBL" not in text and "Warnings: 2" in text
    assert "not financial advice" in text
    assert "ValueError: bad" in alerts.failure(ValueError("bad"))
