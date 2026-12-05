---
title: Risks and Mitigations
tags: [planning, risk]
source: PDR §7
---

# Risks and Mitigations

Biggest risk ≠ bug. It's a backtest that looks good on paper and fails with real money.

| Risk | Like. | Impact | Mitigation |
| --- | --- | --- | --- |
| Overfitting — model memorises past | High | High | Walk-forward only; baseline; no-edge switch; few features → [[ml_model.py]] |
| Look-ahead bias — features use future data | Med | High | Labels shifted forward on purpose; unit test: no feature changes when future rows added |
| psxdata breaks after PSX site change | Med | High | Pinned version; CSV fallback; clear error; paid vendor plan B → [[prices.py]] |
| Unadjusted prices → fake crashes on ex-bonus days | High | High | Adjust on read from config list; warn on ex_flag / gap → [[Corporate Actions]] |
| DB file lost / corrupt | Low | High | Daily backup, keep 30; `export` to CSV → [[db.py]] |
| Unattended run fails silently | Med | Med | Telegram failure alert; run log per day |
| News / fundamentals / long horizon unbacktestable | High | Med | Archive daily from day 1; paper tracking only proof, stated in reports |
| News feeds move / go quiet | Med | Med | Several feeds; factor drops out with warning, not 0 → [[news.py]] |
| Thin trading in small caps | Med | Med | Liquid KSE-100 watchlist; min avg volume filter |
| Price limits / halts break stops | Low | Med | Report shows gap risk; 20% position cap → [[Risk and Position Sizing]] |
| Manual economic inputs stale | High | Low | Last-updated date shown; warn after 45 days → [[Economic Score]] |
| LLM misreads headline / costs too much | Low | Low | Optional; JSON schema check; $5/mo cap; keyword fallback; `news_model` logged → [[sentiment.py]] |
| Switching LLM changes news scores | Med | Low | `news_model` column in [[Storage Schema]] traces it |
| Placeholder fees wrong | Med | Med | Items marked `TODO: confirm`; backtest warns → [[Trading Costs]] |
| User trusts bot too much | Med | High | Confidence labels, reasons, disclaimer, 3-month paper gate |

> [!danger] Review hotspots
> Labels, dates, position sizing — where expensive bugs hide. Review those diffs closest.
