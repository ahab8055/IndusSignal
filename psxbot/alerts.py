"""Telegram alerts: daily summary after a run, failure alert on any exception. FR-UI-05.

Token + chat id live only in .env. Messages are plain text (no parse_mode), so headline or
error text can't inject markup. An alert that fails to send is logged, never raised: it must
not hide the run's real result.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.request
from collections.abc import Callable
from pathlib import Path

from psxbot.signals import Signal

log = logging.getLogger(__name__)

API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_LEN = 4000  # Telegram limit is 4096


def _post(url: str, payload: dict) -> None:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15):
        pass


def send(text: str, token: str | None = None, chat_id: str | None = None,
         post: Callable[[str, dict], None] = _post) -> bool:
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        log.warning("Telegram not set up (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID); alert skipped")
        return False
    try:
        post(API.format(token=token), {"chat_id": chat_id, "text": text[:MAX_LEN]})
    except Exception as e:  # never raise from an alert
        # str(e) of urllib errors can include the URL, which holds the token: don't log it
        log.warning("Telegram alert failed: %s", type(e).__name__)
        return False
    return True


def summary(sigs: list[Signal], bar_date, report_path: Path | str, n_warnings: int) -> str:
    acts = [s for s in sigs if s.action != "HOLD"]
    lines = [f"PSX signals {bar_date} — signals only, not financial advice."]
    for s in acts:
        extra = (f" {s.shares} sh, stop {s.stop:,.2f}, target {s.target:,.2f}"
                 if s.action == "BUY" else "")
        lines.append(f"{s.action} {s.symbol} ({s.horizon}, {s.confidence}){extra}")
    if not acts:
        lines.append("No BUY/SELL today; all HOLD.")
    lines.append(f"Warnings: {n_warnings}. Report: {report_path}")
    return "\n".join(lines)


def failure(exc: BaseException) -> str:
    return (f"PSX bot daily run FAILED: {type(exc).__name__}: {str(exc)[:500]}\n"
            "See logs/ for details. No signals were issued for this run.")
