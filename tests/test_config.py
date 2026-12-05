"""Tests for config loading. NFR-09."""

from pathlib import Path

import pytest
import yaml

from psxbot.config import load_config

ROOT = Path(__file__).resolve().parent.parent


def _write(tmp_path, data, name="config.yaml"):
    p = tmp_path / name
    p.write_text(yaml.safe_dump(data))
    return p


def _base():
    return yaml.safe_load((ROOT / "config.yaml").read_text())


def test_repo_config_loads():
    cfg = load_config(ROOT / "config.yaml", ROOT / "nonexistent.yaml")
    assert len(cfg.watchlist) == 8


def test_nfr09_weights_normalise_per_horizon(tmp_path):
    d = _base()
    d["weights"] = {"short": {"technical": 2, "ml": 2}, "long": {"technical": 1, "news": 3}}
    cfg = load_config(_write(tmp_path, d), tmp_path / "none.yaml")
    assert cfg.weights["short"] == {"technical": 0.5, "ml": 0.5}
    assert cfg.weights["long"]["news"] == pytest.approx(0.75)


@pytest.mark.parametrize("path,value", [
    (("weights", "short", "technical"), -0.1),
    (("risk", "risk_per_trade"), -0.01),
    (("risk", "max_position"), 1.5),
])
def test_nfr09_bad_values_rejected(tmp_path, path, value):
    d = _base()
    node = d
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    with pytest.raises(ValueError, match=path[0]):
        load_config(_write(tmp_path, d), tmp_path / "none.yaml")


def test_nfr09_bad_corporate_action_type_rejected(tmp_path):
    d = _base()
    d["corporate_actions"] = [{"symbol": "LUCK", "ex_date": "2026-01-01", "type": "merger"}]
    with pytest.raises(ValueError, match="corporate_actions"):
        load_config(_write(tmp_path, d), tmp_path / "none.yaml")


def test_nfr09_user_settings_override(tmp_path):
    cfg_path = _write(tmp_path, _base())
    user = _write(tmp_path, {"news_llm": "anthropic/claude-haiku-5-5",
                             "risk": {"risk_per_trade": 0.02}}, "user_settings.yaml")
    cfg = load_config(cfg_path, user)
    assert cfg.news_llm == "anthropic/claude-haiku-5-5"
    assert cfg.risk.risk_per_trade == 0.02
    assert cfg.risk.max_position == 0.20  # untouched sibling kept by deep merge
