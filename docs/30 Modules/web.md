---
title: web
type: module
status: tested
phase: 9
requirements: [FR-UI-06, FR-UI-07, FR-UI-04]
tags: [module]
---

# `web/` (React app)

Vite + React + TypeScript + Tailwind; charts with `lightweight-charts`. Talks only to [[api.py]]. Build: `make web` → `web/dist`, served by the API. Dev: `make web-dev` (port 5173, proxies `/api`).

| Page | Shows |
| --- | --- |
| Today | Latest signals table; "Analyze watchlist now"; click a stock to open it |
| Stock | Search any PSX symbol; Analyze now; add/remove watchlist; signal card, **buy vs sell pressure** (FR-TECH-05), **when to sell / buy again** (FR-SIG-07), candles + SMA50/200 + markers + stop/target, headlines |
| Backtest | Strategy vs buy-and-hold curve, stats, saved runs |
| Paper tracking | Days vs 60-day gate, evaluation table, hit-rate curve, record-my-trade form |
| Settings | Watchlist editor, news model picker, key status, LLM spend |

- No router, no state library: page + symbol in `main.tsx`, one `useApi` hook (`api.ts`), shared pieces in `ui.tsx`.
- Footer on every page: signals only, not financial advice (FR-UI-04, NFR-12). Pressure is labelled an estimate; plan says "conditions, not date predictions".
- Light/dark follows the system.
- Tests: type check + build in CI only. No component tests (add when UI logic grows beyond display).
