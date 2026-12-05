---
title: Req - ML
tags: [requirements, ml]
source: SRS §3.3
modules: ["[[ml_model.py]]"]
---

# Machine-learning prediction (ML)

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-ML-01 | Classifier predicting whether 5-day forward return beats trading costs | M |
| FR-ML-02 | Train on all watchlist stocks together, normalised features | S |
| FR-ML-03 | Accuracy via **walk-forward testing only**; compare with naive baseline | M |
| FR-ML-04 | Zero weight when not beating baseline by ≥ 2 pp; say so in report | M |
| FR-ML-05 | Retrain at most weekly; save model with its date | S |

> [!danger] Highest-risk area
> Overfitting + look-ahead bias. See [[Risks and Mitigations]], NFR-04, NFR-05 in [[Req - NFR]].

Implemented by [[ml_model.py]]. Score mapping → [[ML Score]].
