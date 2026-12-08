"""Factor scores -> action, confidence, stop, target, size, exit plan. FR-SIG-01..07.

Logic: docs/40 Logic/Signal Scoring.md, Confidence.md, Risk and Position Sizing.md.
Signals only: nothing here places an order.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

from psxbot.config import Config, Risk

STOP_ATR = {"short": 2, "long": 4}
REWARD_RISK = 2


@dataclass
class Signal:
    symbol: str
    horizon: str
    action: str
    score: float | None
    confidence: str
    price: float
    stop: float | None = None
    target: float | None = None
    shares: int | None = None
    factor_scores: dict[str, float | None] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    note: str | None = None


def _available(scores: dict[str, float | None], weights: dict[str, float]) -> dict[str, float]:
    return {k: v for k, v in scores.items() if v is not None and weights.get(k, 0) > 0}


def combine(scores: dict[str, float | None], weights: dict[str, float]) -> float | None:
    """FR-SIG-01: weighted mean over available factors only; a missing one never pulls to 0."""
    avail = _available(scores, weights)
    if not avail:
        return None
    return sum(weights[k] * v for k, v in avail.items()) / sum(weights[k] for k in avail)


def action(score: float | None, thresholds: dict[str, float]) -> str:
    """FR-SIG-02: strict thresholds, so exactly +/-0.25 is HOLD."""
    if score is None:
        return "HOLD"
    if score > thresholds["buy"]:
        return "BUY"
    return "SELL" if score < thresholds["sell"] else "HOLD"


def confidence(score: float | None, scores: dict[str, float | None],
               weights: dict[str, float]) -> str:
    """FR-SIG-03: c = |S| x share of available factors agreeing in sign with S."""
    avail = _available(scores, weights)
    if score is None or not avail or score == 0:
        return "Low"
    agree = sum(math.copysign(1, v) == math.copysign(1, score) and v != 0
                for v in avail.values()) / len(avail)
    c = abs(score) * agree
    return "High" if c >= 0.35 else "Medium" if c >= 0.15 else "Low"


def size(entry: float, atr: float, horizon: str, risk: Risk) -> tuple[float, float, int]:
    """FR-SIG-04/05: ATR stop, 2R target, shares risking risk% capped at max_position."""
    stop = entry - STOP_ATR[horizon] * atr
    target = entry + REWARD_RISK * (entry - stop)
    by_risk = risk.account_pkr * risk.risk_per_trade / (entry - stop)
    by_cap = risk.account_pkr * risk.max_position / entry
    return stop, target, max(math.floor(min(by_risk, by_cap)), 0)


def build(symbol: str, horizon: str, scores: dict[str, float | None], price: float,
          atr: float | None, cfg: Config, reasons: list[str] | None = None) -> Signal:
    weights = cfg.weights[horizon]
    s = combine(scores, weights)
    sig = Signal(symbol, horizon, action(s, cfg.thresholds), s,
                 confidence(s, scores, weights), price, factor_scores=dict(scores),
                 reasons=list(reasons or []))
    ov = cfg.signal_overrides.get(symbol)
    if ov and ov.horizon in (None, horizon):  # FR-SIG-06
        sig.action, sig.note = ov.action, ov.note
    if sig.action == "BUY":
        if atr is None or not atr > 0 or not price > 0:
            sig.action, sig.note = "HOLD", "BUY downgraded: no ATR to size a stop"
        else:
            sig.stop, sig.target, sig.shares = size(price, atr, horizon, cfg.risk)
    return sig


def _ok(x) -> bool:
    return x is not None and not math.isnan(x)


def plan(sig: Mapping, levels: Mapping, thresholds: dict[str, float], trades=None,
         weights: dict[str, float] | None = None) -> dict:
    """FR-SIG-07: when to sell and when to buy (again), as price levels and score conditions.

    sig: stored signal (action, horizon, score, stop, target, factor_scores).
    levels: latest indicator row (close, sma20, sma50, sma200).
    trades: backtest trades of the short strategy -> typical holding time. No date forecast.
    weights: this horizon's factor weights, so a factor that is not used is never blamed.
    """
    act, s, long = sig["action"], sig.get("score") or 0.0, sig["horizon"] == "long"
    buy_t, sell_t = thresholds["buy"], thresholds["sell"]
    flip = f"Signal turns SELL: score below {sell_t:+.2f} (now {s:+.2f})"
    sell, buy = [], []
    if act == "SELL":
        sell.append(f"Now: signal is SELL (score {s:+.2f})")
    elif act == "BUY" and _ok(sig.get("target")) and _ok(sig.get("stop")):
        sell += [f"Take profit: price reaches target {sig['target']:,.2f}",
                 f"Cut loss: price falls to stop {sig['stop']:,.2f}", flip]
    else:
        sell.append(flip)
    if act == "BUY":
        buy.append(f"Now: signal is BUY (score {s:+.2f})")
        buy.append(f"After you sell: buy again when the score is back above {buy_t:+.2f}")
    else:
        buy.append(f"Score rises above {buy_t:+.2f} (now {s:+.2f}, needs {buy_t - s:+.2f})")
        c = levels.get("close")
        for key, label in ((("sma200", "200-day average"),) if long else
                           (("sma20", "SMA20"), ("sma50", "SMA50"))):
            if _ok(c) and _ok(levels.get(key)) and c < levels[key]:
                buy.append(f"Helps: close back above {label} ({levels[key]:,.2f})")
        used = sig.get("factor_scores") or {}
        used = _available(used, weights) if weights else used
        weak = sorted((v, k) for k, v in used.items() if v is not None and v < 0)
        if weak:
            buy.append("Holding it back: " + ", ".join(f"{k} {v:+.2f}" for v, k in weak))
    typical = None
    if not long and trades is not None and len(trades):
        days = (trades["exit_date"] - trades["entry_date"]).dt.days
        typical = {"trades": len(trades), "median_days": float(days.median()),
                   "exits": {k: float(v) for k, v in
                             trades["reason"].value_counts(normalize=True).items()}}
    return {"action": act, "score": s, "sell_when": sell, "buy_when": buy, "typical": typical}
