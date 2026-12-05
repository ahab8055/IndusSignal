---
title: Risk and Position Sizing
tags: [logic, risk]
source: PDR §4
requirements: [FR-SIG-04, FR-SIG-05]
---

# Risk and Position Sizing (BUY only)

- Short-term stop = entry − 2 × ATR14
- Long-term stop = entry − 4 × ATR14
- Target = entry + 2 × (entry − stop)
- Shares = (account × risk %) ÷ (entry − stop), capped so position ≤ **20%** of account, rounded **down**

Risk 1%/trade, max position 20% — **confirmed 2026-12-05**. Trading costs → [[Trading Costs]].

> [!example] Worked example — must be a unit test
> Account Rs 1,000,000, risk 1% → Rs 10,000 at risk. Entry Rs 300, ATR 6 → short stop Rs 288.
> 10,000 ÷ 12 = 833 shares (Rs 249,900) > 20% cap (Rs 200,000) → **666 shares**.

> [!danger] Gap risk
> Daily price limits + trading halts can skip stops. Report shows gap risk; 20% cap limits damage.

Module: [[signals.py]]. AC-6 in [[Acceptance Criteria]].
