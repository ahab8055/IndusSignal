---
title: Constraints and Assumptions
tags: [overview, constraints]
source: [SRS §2.3, §2.4]
---

# Constraints and Assumptions

## Constraints
> [!warning] No official PSX API
> Free price data comes from libraries scraping the PSX data portal (`psxdata`). Can break on PSX site change. Mitigation in [[Risks and Mitigations]].

- **Data licensing** — redistributing PSX data needs PSX licence. Personal use only (NFR-12).
- **Signals only** — must not hold broker passwords or place orders (NFR-06).
- **Regulation** — if signals ever shared/sold, SECP rules on investment advice may apply; check first.
- **Market hours** — end-of-day data; PSX timetable (shorter Friday) decides run time.

## Assumptions
- Watchlist = liquid stocks, mostly KSE-100, with enough volume for indicators.
- User updates SBP policy rate, inflation, IMF status in `config.yaml` → [[Economic Score]].
- ≥ **250 trading days** history per stock (200-day MA + model training).
- Prediction uncertain. Bot's job: apply rules consistently, not guarantee returns.
