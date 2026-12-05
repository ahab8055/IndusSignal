---
title: ml_model.py
type: module
status: planned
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
