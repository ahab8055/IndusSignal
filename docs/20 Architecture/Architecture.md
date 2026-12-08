---
title: Architecture
tags: [architecture]
source: PDR §2, §3
---

# Architecture

Daily pipeline: **4 sources → 5 factors → 1 engine**. Runs top to bottom once/day after PSX close. Each analysis step turns its source into a score −1…+1; [[signals.py]] combines them. Only step touching money (placing trade) stays with the user.

```mermaid
graph TD
    CFG[config.yaml] --> C[config.py]
    PSX[psxdata / CSV / synthetic] --> P[prices.py]
    RSS[RSS + Google News] --> N[news.py]
    YF[yfinance] --> M[macro.py]
    SCR[PSX screener / config overrides] --> F[fundamentals.py]
    P --> T[technical.py]
    T --> ML[ml_model.py]
    N --> S[sentiment.py]
    T -- technical score --> SIG[signals.py]
    ML -- ML score --> SIG
    S -- news score --> SIG
    M -- economic score --> SIG
    F -- fundamental score --> SIG
    C --> SIG
    SIG --> TR[tracker.py]
    SIG --> R[report.py]
    P --> B[backtest.py]
    TR --> DB[(data/psxbot.db)]
    DB --> D[api.py + web app]
    R --> REP[reports/*.html, *.md]
    R -.-> U((User places trade))
    class C,P,N,M,F,T,ML,S,SIG,TR,R,B,D internal-link;
```

## Design rules
- One job per module; talk only via pandas DataFrames or small dataclasses → any module testable/swappable alone (NFR-08).
- Missing factor never drags score to 0 → [[Signal Scoring]].
- All stored data in one SQLite file → [[Storage Schema]]. Prices adjusted on read → [[Corporate Actions]].
- Source failure → factor drops out with warning (NFR-02, FR-MACRO-04).

See [[Module Map]], [[File Layout]].
