"""Tests for signal scoring + sizing + exit plan. FR-SIG-01..07, AC-6."""

import random
from pathlib import Path

import pandas as pd
import pytest

from psxbot import signals
from psxbot.config import Risk, SignalOverride, load_config

ROOT = Path(__file__).resolve().parent.parent
RISK = Risk(account_pkr=1_000_000, risk_per_trade=0.01, max_position=0.20)
TH = {"buy": 0.25, "sell": -0.25}


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml", ROOT / "none.yaml")


def test_ac6_worked_example_666_shares():
    # Rs 1,000,000, 1% risk, entry 300, ATR 6 -> stop 288; 10,000/12 = 833 > 20% cap -> 666
    stop, target, shares = signals.size(300, 6, "short", RISK)
    assert (stop, target, shares) == (288, 324, 666)


def test_long_stop_uses_4_atr():
    stop, target, _ = signals.size(300, 6, "long", RISK)
    assert (stop, target) == (276, 348)


def test_fr_sig_04_05_size_never_breaks_risk_or_cap():
    rnd = random.Random(0)
    for _ in range(500):
        entry, atr = rnd.uniform(5, 3000), rnd.uniform(0.01, 200)
        h = rnd.choice(["short", "long"])
        stop, _, shares = signals.size(entry, atr, h, RISK)
        assert shares * entry <= RISK.account_pkr * RISK.max_position
        assert shares * (entry - stop) <= RISK.account_pkr * RISK.risk_per_trade + 1e-6


def test_fr_sig_01_missing_factor_does_not_pull_to_zero():
    w = {"technical": 0.4, "ml": 0.25, "news": 0.25, "economic": 0.1}
    assert signals.combine({"technical": 0.6, "ml": None, "news": None, "economic": None},
                           w) == pytest.approx(0.6)
    assert signals.combine({"technical": 0.6, "news": 0.2}, w) == pytest.approx(
        (0.4 * 0.6 + 0.25 * 0.2) / 0.65)
    assert signals.combine({"technical": None}, w) is None
    assert signals.combine({"fundamentals": 0.9}, {"fundamentals": 0.0}) is None  # weight 0


@pytest.mark.parametrize("s,a", [(0.25, "HOLD"), (-0.25, "HOLD"), (0.2501, "BUY"),
                                 (-0.2501, "SELL"), (None, "HOLD")])
def test_fr_sig_02_thresholds_strict(s, a):
    assert signals.action(s, TH) == a


def test_fr_sig_03_confidence_bands():
    w = {"a": 1, "b": 1}
    assert signals.confidence(0.5, {"a": 0.5, "b": 0.5}, w) == "High"      # 0.5 x 1
    assert signals.confidence(0.5, {"a": 0.9, "b": -0.1}, w) == "Medium"   # 0.5 x 0.5
    assert signals.confidence(0.2, {"a": 0.2, "b": -0.2}, w) == "Low"      # 0.2 x 0.5
    assert signals.confidence(None, {}, w) == "Low"


def test_build_buy_has_stop_target_size(cfg):
    sig = signals.build("LUCK", "short", {"technical": 0.8}, 300, 6, cfg, ["why"])
    assert sig.action == "BUY" and sig.shares == 666 and sig.stop == 288
    assert sig.reasons == ["why"]
    hold = signals.build("LUCK", "short", {"technical": 0.1}, 300, 6, cfg)
    assert hold.action == "HOLD" and hold.shares is None


def test_buy_without_atr_downgraded(cfg):
    sig = signals.build("LUCK", "short", {"technical": 0.8}, 300, float("nan"), cfg)
    assert sig.action == "HOLD" and "ATR" in sig.note


def test_fr_sig_06_override_with_note(cfg):
    cfg.signal_overrides = {"LUCK": SignalOverride(action="HOLD", note="results next week",
                                                   horizon="short")}
    s = signals.build("LUCK", "short", {"technical": 0.8}, 300, 6, cfg)
    assert (s.action, s.note) == ("HOLD", "results next week")
    long_ = signals.build("LUCK", "long", {"technical": 0.8}, 300, 6, cfg)
    assert long_.action == "BUY" and long_.note is None  # override was short-only


def test_override_needs_note(tmp_path):
    bad = tmp_path / "u.yaml"
    bad.write_text("signal_overrides: {LUCK: {action: HOLD, note: ''}}\n")
    with pytest.raises(ValueError):
        load_config(ROOT / "config.yaml", bad)


def test_fr_sig_07_plan_buy_uses_signal_levels_and_backtest_holding_time():
    trades = pd.DataFrame({
        "entry_date": pd.to_datetime(["2026-01-05", "2026-02-02", "2026-03-02"]),
        "exit_date": pd.to_datetime(["2026-01-09", "2026-02-12", "2026-03-04"]),
        "reason": ["target", "stop", "target"]})
    sig = {"action": "BUY", "horizon": "short", "score": 0.5, "stop": 288.0, "target": 324.0}
    p = signals.plan(sig, {"close": 300.0}, TH, trades)
    assert any("324.00" in s for s in p["sell_when"])
    assert any("288.00" in s for s in p["sell_when"])
    assert any("-0.25" in s for s in p["sell_when"])  # signal flip is an exit too
    assert any("+0.25" in s for s in p["buy_when"])   # re-entry condition
    assert p["typical"]["median_days"] == 4 and p["typical"]["trades"] == 3
    assert p["typical"]["exits"]["target"] == pytest.approx(2 / 3)


def test_fr_sig_07_plan_hold_names_gap_levels_and_weak_factors():
    sig = {"action": "HOLD", "horizon": "short", "score": 0.05, "stop": None, "target": None,
           "factor_scores": {"technical": 0.3, "news": -0.4, "ml": None}}
    p = signals.plan(sig, {"close": 95.0, "sma20": 100.0, "sma50": 90.0}, TH, pd.DataFrame())
    assert "needs +0.20" in p["buy_when"][0]
    assert any("SMA20 (100.00)" in s for s in p["buy_when"])
    assert not any("SMA50" in s for s in p["buy_when"])  # already above it
    assert any("news -0.40" in s for s in p["buy_when"])
    assert p["typical"] is None and len(p["sell_when"]) == 1  # no trades, no stop/target
    unused = signals.plan(sig, {}, TH, None, weights={"technical": 1.0, "news": 0.0})
    assert not any("news" in s for s in unused["buy_when"])  # weight 0: not blamed


def test_fr_sig_07_plan_long_has_no_holding_time_and_sell_is_now():
    sig = {"action": "SELL", "horizon": "long", "score": -0.4}
    p = signals.plan(sig, {"close": 90.0, "sma200": 100.0, "sma20": float("nan")}, TH, None)
    assert p["sell_when"][0].startswith("Now") and p["typical"] is None
    assert any("200-day average" in s for s in p["buy_when"])
