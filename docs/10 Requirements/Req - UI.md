---
title: Req - UI
tags: [requirements, ui]
source: SRS §3.9
modules: ["[[report.py]]", "[[main.py]]", "[[api.py]]", "[[web]]"]
---

# Reports and interface (UI)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-UI-01 | CLI commands: `analyze`, `backtest`, `evaluate`, `demo` | M |
| FR-UI-02 | Summary table in terminal | M |
| FR-UI-03 | Dated HTML + Markdown report: signals, reasons, headlines, risk levels | M |
| FR-UI-04 | "Not financial advice" reminder in every report | M |
| FR-UI-05 | Daily summary by email / Telegram | ~~C~~ → **M** (2026-12-05): Telegram + failure alert |
| FR-UI-06 | Web dashboard with charts | ~~C~~ → **M** (2026-12-05) |
| FR-UI-07 | Web app: search any PSX stock, analyze on demand, edit watchlist; local only, no login (added 2026-12-09) | S |

FR-UI-01 → [[main.py]] ([[CLI]]). FR-UI-02…04 → [[report.py]]. FR-UI-06/07 → [[api.py]] + [[web]] (React app; replaced Streamlit [[dashboard.py]] 2026-12-09).
