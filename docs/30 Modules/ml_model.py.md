---
title: ml_model.py
type: module
status: tested
phase: 3
requirements: [FR-ML-01, FR-ML-02, FR-ML-03, FR-ML-04, FR-ML-05]
tags: [module]
---

> [!info] Model files
> `models/ml_YYYY-MM-DD.joblib` + same-name `.json` with metrics (accuracy, baseline, edge). No MLflow.

# `ml_model.py`

Build features + labels; walk-forward training; predict. Output: probability, accuracy, baseline, edge flag.

- Model: scikit-learn HistGradientBoosting, pooled across watchlist, normalised features, few features.
- Label: 5-day forward return > trading costs. Labels shifted forward **on purpose** — features must not see future (NFR-05).
- No-edge switch: weight 0 unless walk-forward accuracy ≥ baseline + 2 pp → [[ML Score]].
- Retrain ≤ weekly; save `models/ml_YYYY-MM-DD.joblib`.
- Required test: adding future rows changes no feature; test fails on deliberate leak.
- Reqs: [[Req - ML]]. Risks: [[Risks and Mitigations]].

## As built (Phase 3, 2026-12-06)
- Features (10, scale-free → pooled): 1/5/20-day returns, distance from SMA20/SMA50, RSI/100, MACD hist / close, ATR %, volume ratio, Bollinger position.
- Label: buy D+1 open → sell D+5 close; 1 if return beats round-trip cost (from `costs.py`, Rs 200k trade = account × max position). Same fills as [[backtest.py]].
- Walk-forward: monthly blocks after 250 trading days; train only on rows whose label was known (D+5 close) **before** the block starts — stops label overlap leaking into the test month.
- Baseline: training set's majority class. Edge gate: accuracy ≥ baseline + 2 pp.
- Leak guards: `no_lookahead()` check (planted future-return feature caught in test); warning if accuracy > 70%.
- `main.py train [--force]`; reuses model < 7 days old.
- **First live run:** 55.3% vs baseline 66.5% (1,800 test rows, 8 stocks) → **no edge, ML weight 0**. Only 40% of 5-day trades beat costs, so "never" is a strong baseline.

## Changed (2026-12-09)
- `load_or_train(..., allow_train=False)`: never trains; newest saved model of any age, or `{}` = ML off. Used by on-demand runs from [[api.py]].
