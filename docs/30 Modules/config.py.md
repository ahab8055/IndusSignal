---
title: config.py
type: module
status: tested
phase: 1
requirements: [NFR-09]
tags: [module]
---

# `config.py`

Load + validate settings from `config.yaml`; normalise factor weights so they sum to 1.

- Status: **tested** (Phase 1, 2026-12-06).
- Holds: watchlist, weights, thresholds, risk limits, costs, manual economic inputs, sector sensitivity, fundamentals overrides, signal overrides (FR-SIG-06), LLM provider/model list + prices + monthly cap.
- Trading cost items → [[Trading Costs]].
- Model choice precedence: `--llm` flag > `user_settings.yaml` (gitignored, written by [[dashboard.py]]) > `config.yaml`.
- Weights per horizon → [[Signal Scoring]].
- Used by every module → [[Module Map]].

## Changed (2026-12-09)
- `save_user_settings(updates)`: merge keys into `user_settings.yaml`. Used for `news_llm` ([[llm.py]]) and `watchlist` ([[api.py]]).
