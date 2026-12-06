---
title: report.py
type: module
status: tested
phase: 5
requirements: [FR-UI-02, FR-UI-03, FR-UI-04]
tags: [module]
---

# `report.py`

Terminal table, dated HTML + Markdown reports in `reports/`.

- Contents: signals, reasons, top headlines, risk levels, ML accuracy vs baseline, stale manual inputs, data gaps, gap risk.
- Must record config, data dates, model version (NFR-10).
- Must include not-financial-advice disclaimer (FR-UI-04, NFR-12).
- Reqs: [[Req - UI]].

## Built (Phase 5, 2026-12-06)
- One block list → Markdown + HTML (`reports/YYYY-MM-DD.*`, demo → `demo_` prefix). Everything escaped (headlines untrusted).
- Sections: signals table, details for BUY/SELL/overridden (factors, size, reasons), top headlines, ML reason, paper-tracking stats, warnings (captured from logging during run), gap risk, unproven statement, run record (config sha256, ML version, news model, last price dates), disclaimer top + bottom.
