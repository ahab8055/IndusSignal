---
title: signals.py
type: module
status: planned
phase: 5
requirements: [FR-SIG-01, FR-SIG-02, FR-SIG-03, FR-SIG-04, FR-SIG-05, FR-SIG-06]
tags: [module]
---

# `signals.py`

Weighted combination → action, confidence, stop, target, size. Output: Signal object per stock + horizon.

- [[Signal Scoring]] → [[Confidence]] → [[Risk and Position Sizing]].
- PDR worked example (Rs 1,000,000 → 666 shares) **must be a test case**.
- User overrides from config with note (FR-SIG-06).
- Reqs: [[Req - SIG]].
