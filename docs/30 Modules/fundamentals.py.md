---
title: fundamentals.py
type: module
status: planned
phase: 5
requirements: [FR-FUND-01, FR-FUND-02, FR-FUND-03]
tags: [module]
---

# `fundamentals.py`

Read screener values or config overrides; score valuation. Output: score or None.

- Inputs: P/E, dividend yield, ROE. Config overrides win.
- None → factor excluded, weight redistributed.
- Long horizon only (weight 0.35) → [[Fundamentals Score]].
- Reqs: [[Req - FUND]].
