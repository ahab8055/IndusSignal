---
title: Glossary
tags: [overview, glossary]
source: [SRS §1.3]
---

# Glossary

| Term | Meaning |
| --- | --- |
| PSX | Pakistan Stock Exchange |
| KSE-100 | PSX benchmark index of 100 companies |
| OHLCV | Open, high, low, close, volume for one trading day |
| ATR | Average True Range — typical daily price move; drives stops in [[Risk and Position Sizing]] |
| Signal | BUY/HOLD/SELL for one stock + horizon, score −1…+1, with reasons. See [[Signal Scoring]] |
| Short term | Holding ~5–20 trading days |
| Long term | Holding 3 months+ |
| Paper trade | Simulated trade, no real money |
| LLM | Large language model — here Claude, optional news scoring |
| SBP | State Bank of Pakistan (sets policy rate) |
| SECP | Securities and Exchange Commission of Pakistan |
| PDR | Preliminary Design Review (`PRD.md` in repo root) |
| Walk-forward | Train on past, test on next unseen window, roll forward. Only accepted accuracy method (FR-ML-03) |
| Look-ahead bias | Feature accidentally uses future data. Guarded by NFR-05 test |
