---
title: db.py
type: module
status: tested
phase: 1
requirements: [FR-EVAL-03, FR-DATA-04, NFR-09]
tags: [module]
---

# `db.py`

Open `data/psxbot.db` (WAL), apply `schema.sql` when `PRAGMA user_version` is behind, read/write helpers via `sqlite3` + `pandas.read_sql`.

- Daily backup with SQLite backup API → `backups/psxbot_YYYY-MM-DD.db`, keep last 30.
- `python main.py export <table>` → CSV for Excel.
- Schema → [[Storage Schema]]. Used by every module that stores data → [[Module Map]].
