"""Load and validate config.yaml (+ user_settings.yaml overrides). NFR-09."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class Risk(BaseModel):
    account_pkr: float = Field(gt=0)
    risk_per_trade: float = Field(gt=0, le=1)
    max_position: float = Field(gt=0, le=1)


class CorporateAction(BaseModel):
    symbol: str
    ex_date: dt.date
    type: Literal["bonus", "split", "right", "dividend"]
    ratio: float | None = Field(default=None, gt=0)  # bonus fraction or split n
    amount: float | None = Field(default=None, gt=0)  # PKR per share (dividend / rights value)


class SignalOverride(BaseModel):
    """FR-SIG-06: user forces a stock's action; the note shows in the report."""
    action: Literal["BUY", "HOLD", "SELL"]
    note: str = Field(min_length=1)
    horizon: Literal["short", "long"] | None = None  # None = both


class Config(BaseModel):
    # Sections later phases use stay loosely typed until those phases tighten them.
    model_config = ConfigDict(extra="allow")

    watchlist: list[str] = Field(min_length=1)
    lookback_days: int = Field(gt=0)
    benchmark: str = "KSE100"
    weights: dict[str, dict[str, float]]
    thresholds: dict[str, float]
    risk: Risk
    costs: dict[str, Any]
    corporate_actions: list[CorporateAction] = []
    # Phase 4: news + LLM (FR-NEWS-01..04, NFR-11), macro (FR-MACRO-01..03)
    companies: dict[str, dict[str, Any]] = {}
    sector_keywords: dict[str, list[str]] = {}
    market_keywords: list[str] = []
    news: dict[str, Any] = {}
    news_llm: str = "keywords"
    llm_monthly_cap_usd: float = Field(default=5, ge=0)
    cloud_models: list[dict[str, Any]] = []
    macro: dict[str, Any] = {}
    sector_sensitivity: dict[str, dict[str, float]] = {}
    # Phase 5: fundamentals (FR-FUND-02), overrides (FR-SIG-06)
    fundamentals_overrides: dict[str, dict[str, float]] = {}
    signal_overrides: dict[str, SignalOverride] = {}

    @field_validator("weights")
    @classmethod
    def _normalise(cls, v: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
        out = {}
        for horizon, w in v.items():
            if any(x < 0 for x in w.values()):
                raise ValueError(f"weights.{horizon}: weights must be >= 0")
            total = sum(w.values())
            if total <= 0:
                raise ValueError(f"weights.{horizon}: weights must sum to > 0")
            out[horizon] = {k: x / total for k, x in w.items()}
        return out


def _deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        both_dicts = isinstance(v, dict) and isinstance(out.get(k), dict)
        out[k] = _deep_merge(out[k], v) if both_dicts else v
    return out


def load_config(
    path: str | Path = "config.yaml", user_path: str | Path = "user_settings.yaml"
) -> Config:
    """Read config.yaml, overlay user_settings.yaml if present, validate.

    Raises ValueError naming the bad field.
    """
    raw = yaml.safe_load(Path(path).read_text()) or {}
    user = Path(user_path)
    if user.exists():
        raw = _deep_merge(raw, yaml.safe_load(user.read_text()) or {})
    try:
        return Config.model_validate(raw)
    except ValidationError as e:
        raise ValueError(f"Bad config in {path}: {e}") from e


def save_user_settings(updates: dict, path: str | Path = "user_settings.yaml") -> None:
    """Merge updates into user_settings.yaml, keeping its other keys (lists are replaced)."""
    path = Path(path)
    data = (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}
    path.write_text(yaml.safe_dump(_deep_merge(data, updates), sort_keys=False))
