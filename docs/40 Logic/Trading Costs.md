---
title: Trading Costs
tags: [logic, costs]
source: user decision 2026-12-05 (Finqalab schedule)
requirements: [FR-EVAL-01, NFR-09]
---

# Trading Costs (Finqalab, per side)

Broker: **Finqalab** (operated via Next Capital Limited). Charged on **every buy and every sell** in [[backtest.py]] and the label threshold in [[ML Score]].

| Item | Value | Status |
| --- | --- | --- |
| Commission, price ≥ Rs 12 | 0.25% of trade value | confirmed |
| Commission, price < Rs 12 | Rs 0.03 per share | confirmed |
| Sales tax on commission | 15% of commission | `TODO: confirm` (Sindh rate assumed) |
| CDC transaction fee | 0.0036% of value, min Rs 5 | from user-shared schedule |
| PSX / SECP / NCCPL levies | 0.02% placeholder | `TODO: confirm` from contract note |

$$
\text{cost}_{side} = c + 0.15\,c + \max(0.000036\,V,\ 5) + 0.0002\,V
$$

$c$ = commission, $V$ = trade value (PKR). Each item is its own key in `config.yaml`; backtest warns while any is `TODO: confirm`.

> [!note] Welcome rate
> 0.15% for 90 days on accounts opened by 2026-12-31. **Backtest ignores it** (would flatter results). Optional `welcome_rate_until` date in config applies it to live sizing only.

> [!info] Excluded on purpose
> - CDC custody 0.005625%/month on holdings (~0.07%/yr) — too small to change a signal.
> - Fixed NCCPL fees (Rs 476 one-time, ~Rs 400/yr, bi-annual CGT fee) — not per trade.
> - Capital gains tax — depends on holding period + filer status. Returns shown **pre-tax**.

Decision → [[Decisions and Open Questions]].
