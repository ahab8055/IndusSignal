"""Tests for trading costs. FR-EVAL-01, docs/40 Logic/Trading Costs.md worked examples."""

import logging
from pathlib import Path

import pytest

from psxbot.config import load_config
from psxbot.costs import side_cost, warn_unconfirmed

ROOT = Path(__file__).resolve().parent.parent
COSTS = load_config(ROOT / "config.yaml", ROOT / "none.yaml").costs


def test_fr_eval_01_cost_rs300_x_1000():
    # V=300,000: commission 750 + tax 112.5 + CDC 10.8 + levy 60
    assert side_cost(300, 1000, COSTS) == pytest.approx(933.3)


def test_fr_eval_01_cost_low_price_rs10_x_5000():
    # V=50,000: commission 0.03*5000=150 + tax 22.5 + CDC min 5 + levy 10
    assert side_cost(10, 5000, COSTS) == pytest.approx(187.5)


def test_warns_while_unconfirmed(caplog):
    with caplog.at_level(logging.WARNING):
        assert warn_unconfirmed(COSTS)
    assert "not yet confirmed" in caplog.text
    assert warn_unconfirmed({**COSTS, "unconfirmed": []}) == []
