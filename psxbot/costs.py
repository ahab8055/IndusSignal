"""Per-side trading cost, Finqalab schedule. docs/40 Logic/Trading Costs.md, FR-EVAL-01."""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


def side_cost(price: float, shares: float, c: dict[str, Any]) -> float:
    """PKR cost of one buy or one sell: commission + sales tax on it + CDC (min) + levies."""
    value = price * shares
    commission = (c["commission_per_share_low"] * shares if price < c["low_price_cutoff"]
                  else c["commission_pct"] * value)
    return (commission * (1 + c["sales_tax_on_commission"])
            + max(c["cdc_pct"] * value, c["cdc_min_pkr"])
            + c["levies_pct"] * value)


def warn_unconfirmed(c: dict[str, Any]) -> list[str]:
    if items := c.get("unconfirmed") or []:
        log.warning("Cost items not yet confirmed from a contract note: %s", ", ".join(items))
    return items
