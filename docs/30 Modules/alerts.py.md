---
title: alerts.py
type: module
status: tested
phase: 6
requirements: [FR-UI-05]
tags: [module]
---

# `alerts.py`

Telegram Bot API `sendMessage` via stdlib `urllib`. Used by `main.py daily`.

- `send` → token + chat id from `.env`; missing → warning, skipped. Plain text, no `parse_mode` (headline/error text can't inject markup). Send failure logged by exception type only (urllib errors can contain the URL = token), never raised.
- `summary` (BUY/SELL lines with size + stop, warning count, report path, disclaimer), `failure` (exception type + message).
- Setup steps: README "Telegram alerts". Status 2026-12-06: token not set yet.
