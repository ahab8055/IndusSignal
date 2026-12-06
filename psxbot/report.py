"""Terminal table + dated Markdown and HTML reports. FR-UI-02..04, NFR-10, NFR-12.

One list of blocks renders to both formats. All text is escaped: headlines are untrusted
web text (NFR-07) and must never become live HTML or break a Markdown table.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from psxbot.signals import Signal

DISCLAIMER = ("Not financial advice. Signals come from a personal research tool; it places no "
              "orders. Check everything yourself before you trade.")
UNPROVEN = ("Only the short-horizon technical strategy has a backtest. News, economic, "
            "fundamentals and the long horizon are unproven until paper tracking "
            "(3 months) shows they work.")
GAP_RISK = ("Gap risk: PSX daily price limits and trading halts can open a stock below its "
            "stop, so a loss can exceed the planned risk. The 20% position cap limits the "
            "damage.")
ENTRY = "Entry = last close; a real order would fill at the next open, which can differ."


class WarningCollector(logging.Handler):
    """Keeps WARNING+ log lines from this run for the report (stale inputs, failed feeds)."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def config_hash(*paths: str | Path) -> str:
    """NFR-10: fingerprint of the settings that produced the report."""
    h = hashlib.sha256()
    for p in map(Path, paths):
        h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()[:12]


def _f(x: float | None, fmt: str = "+.2f") -> str:
    return "n/a" if x is None or pd.isna(x) else format(x, fmt)


def _rows(sigs: list[Signal]) -> list[list[str]]:
    return [[s.symbol, s.horizon, s.action, _f(s.score), s.confidence, _f(s.price, ",.2f"),
             _f(s.stop, ",.2f"), _f(s.target, ",.2f"), "" if s.shares is None else str(s.shares),
             s.note or ""] for s in sigs]


HEAD = ["symbol", "horizon", "action", "score", "confidence", "price", "stop", "target",
        "shares", "note"]


def table(sigs: list[Signal]) -> str:
    """FR-UI-02: terminal summary."""
    return pd.DataFrame(_rows(sigs), columns=HEAD).to_string(index=False)


def blocks(ctx: dict[str, Any]) -> list[tuple]:
    sigs: list[Signal] = ctx["signals"]
    b: list[tuple] = [("h1", ctx["title"])]
    if ctx.get("demo"):
        b.append(("p", "DEMO — synthetic prices, not real data."))
    b += [("p", DISCLAIMER), ("h2", "Signals"), ("table", HEAD, _rows(sigs)), ("p", ENTRY)]
    b.append(("h2", "Details"))
    for s in sigs:
        if s.action == "HOLD" and not s.note:
            continue  # details only for actionable / overridden signals; table has the rest
        b.append(("h3", f"{s.symbol} {s.horizon}: {s.action} ({s.confidence})"))
        items = [f"Score {_f(s.score)}; factors: " + ", ".join(
            f"{k} {_f(v)}" for k, v in s.factor_scores.items())]
        if s.action == "BUY":
            items.append(f"Buy {s.shares} shares near {_f(s.price, ',.2f')}, stop "
                         f"{_f(s.stop, ',.2f')}, target {_f(s.target, ',.2f')}")
        if s.note:
            items.append(f"Override / note: {s.note}")
        b.append(("ul", items + s.reasons))
    heads = ctx.get("headlines", {})
    if any(heads.values()):
        b.append(("h2", "Top headlines"))
        b.append(("table", ["symbol", "score", "scope", "headline", "source"],
                  [[sym, _f(h["score"]), h["scope"], h["title"], h["source"]]
                   for sym, hs in heads.items() for h in hs]))
    ml = ctx.get("ml") or {}
    b.append(("h2", "ML model"))
    b.append(("p", ml.get("reason", "ML not run.")))
    st = ctx.get("stats")
    if st is not None and len(st):
        b.append(("h2", "Paper tracking so far"))
        b.append(("table", ["horizon", "signals", "hit rate", "avg return"],
                  [[r.horizon, str(r.signals), _f(r.hit_rate, ".0%"), _f(r.avg_return, "+.2%")]
                   for r in st.itertuples()]))
    b.append(("h2", "Warnings and data gaps"))
    b.append(("ul", ctx.get("warnings") or ["None."]))
    b += [("h2", "Risk"), ("p", GAP_RISK), ("p", UNPROVEN)]
    b.append(("h2", "Run record"))
    b.append(("ul", [f"Config hash: {ctx['config_hash']}",
                     f"ML model: {ml.get('version', 'n/a')}",
                     f"News model: {ctx.get('news_model') or 'off'}",
                     "Last price date: " + ", ".join(
                         f"{s} {d}" for s, d in ctx.get("data_dates", {}).items())]))
    b.append(("p", DISCLAIMER))
    return b


def _md_cell(x: str) -> str:
    return str(x).replace("|", "\\|").replace("\n", " ")


def to_markdown(bl: list[tuple]) -> str:
    out = []
    for kind, *rest in bl:
        if kind in ("h1", "h2", "h3"):
            out.append("#" * int(kind[1]) + " " + rest[0])
        elif kind == "p":
            out.append(rest[0])
        elif kind == "ul":
            out.append("\n".join(f"- {_md_cell(i)}" for i in rest[0]))
        elif kind == "table":
            head, rows = rest
            out.append("\n".join([f"| {' | '.join(head)} |", "|" + " --- |" * len(head)]
                                 + [f"| {' | '.join(map(_md_cell, r))} |" for r in rows]))
    return "\n\n".join(out) + "\n"


def to_html(bl: list[tuple]) -> str:
    e = html.escape
    out = []
    for kind, *rest in bl:
        if kind in ("h1", "h2", "h3"):
            out.append(f"<{kind}>{e(rest[0])}</{kind}>")
        elif kind == "p":
            out.append(f"<p>{e(rest[0])}</p>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{e(str(i))}</li>" for i in rest[0]) + "</ul>")
        elif kind == "table":
            head, rows = rest
            out.append("<table><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>"
                                 for r in rows) + "</table>")
    title = e(bl[0][1])
    style = ("body{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;"
             "padding:0 1em}table{border-collapse:collapse}td,th{border:1px solid #ccc;"
             "padding:4px 8px;text-align:left}")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{title}</title>"
            f"<style>{style}</style></head><body>{''.join(out)}</body></html>\n")


def write(ctx: dict[str, Any], out_dir: str | Path = "reports",
          prefix: str = "") -> tuple[Path, Path]:
    """FR-UI-03: reports/<prefix>YYYY-MM-DD.md and .html."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    day: dt.date = ctx["date"]
    bl = blocks(ctx)
    md, ht = out_dir / f"{prefix}{day}.md", out_dir / f"{prefix}{day}.html"
    md.write_text(to_markdown(bl))
    ht.write_text(to_html(bl))
    return md, ht
