"""ML factor: pooled classifier, walk-forward accuracy vs baseline, edge gate. FR-ML-01..05.

Label (FR-ML-01): buy at D+1 open, sell at D+5 close; 1 if that return beats round-trip costs.
Shifted forward ON PURPOSE; the last 5 rows per stock have no label. Features use only data
up to D's close (NFR-05). Walk-forward trains only on rows whose label was known (D+5 close)
before the test block starts, so no label peeks into the test period.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from psxbot.costs import side_cost
from psxbot.technical import indicators

log = logging.getLogger(__name__)

HORIZON = 5
MIN_TRAIN_DAYS = 250  # trading days before the first walk-forward block
EDGE_PP = 0.02  # FR-ML-04
SUSPICIOUS_ACC = 0.70  # 5-day direction this predictable on real stocks means a leak
RETRAIN_DAYS = 7  # FR-ML-05


def features(df: pd.DataFrame) -> pd.DataFrame:
    """Scale-free features so stocks can be pooled (FR-ML-02). Row D uses data <= D only."""
    ind = indicators(df)
    c = ind["close"]
    return pd.DataFrame({
        "ret_1d": ind["ret_1d"],
        "ret_5d": c.pct_change(5),
        "ret_20d": c.pct_change(20),
        "dist_sma20": c / ind["sma20"] - 1,
        "dist_sma50": c / ind["sma50"] - 1,
        "rsi": ind["rsi14"] / 100,
        "macd_hist": ind["macd_hist"] / c,
        "atr_pct": ind["atr14"] / c,
        "vol_ratio": ind["vol_ratio"],
        "bb_pos": (c - ind["bb_lower"]) / (ind["bb_upper"] - ind["bb_lower"]),
    }, index=df.index).replace([np.inf, -np.inf], np.nan)


def labels(df: pd.DataFrame, costs: dict, trade_value: float) -> pd.DataFrame:
    """FR-ML-01 label + the date it becomes known. NaN for the last HORIZON rows."""
    entry = df["open"].shift(-1)
    exit_ = df["close"].shift(-HORIZON)
    shares = trade_value / entry
    cost_pct = (side_cost_vec(entry, shares, costs) + side_cost_vec(exit_, shares, costs)) / (
        entry * shares)
    fwd = exit_ / entry - 1
    y = (fwd > cost_pct).astype(float).where(fwd.notna())
    known = pd.Series(df.index, index=df.index).shift(-HORIZON)
    return pd.DataFrame({"y": y, "label_date": known})


def side_cost_vec(price: pd.Series, shares: pd.Series, costs: dict) -> pd.Series:
    return pd.Series([side_cost(p, s, costs) if pd.notna(p) else np.nan
                      for p, s in zip(price, shares, strict=True)], index=price.index)


def dataset(frames: dict[str, pd.DataFrame], costs: dict, trade_value: float) -> pd.DataFrame:
    """Pooled rows: features + y + label_date, indexed by (date, symbol)."""
    parts = []
    for sym, df in frames.items():
        part = features(df).join(labels(df, costs, trade_value))
        part["symbol"] = sym
        parts.append(part)
    data = pd.concat(parts).rename_axis("date").reset_index().set_index(["date", "symbol"])
    feat_cols = [c for c in data.columns if c not in ("y", "label_date")]
    return data.dropna(subset=feat_cols).sort_index()


def _model() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(max_iter=100, max_depth=3, learning_rate=0.05,
                                          random_state=0)


def feature_cols(data: pd.DataFrame) -> list[str]:
    return [c for c in data.columns if c not in ("y", "label_date")]


def walk_forward(data: pd.DataFrame) -> dict[str, Any]:
    """FR-ML-03: monthly expanding-window retrain; out-of-sample accuracy vs majority baseline."""
    cols = feature_cols(data)
    dates = data.index.get_level_values("date")
    uniq = np.sort(dates.unique())
    if len(uniq) <= MIN_TRAIN_DAYS:
        return {"accuracy": None, "baseline": None, "n_test": 0, "edge": False,
                "reason": f"need > {MIN_TRAIN_DAYS} trading days of history"}
    hits = base_hits = n = 0
    for month in pd.PeriodIndex(uniq[MIN_TRAIN_DAYS:], freq="M").unique():
        start = month.start_time
        test = data[(dates >= start) & (dates <= month.end_time) & data["y"].notna()]
        train = data[data["label_date"] < start]  # label known before block -> no peeking
        if test.empty or train["y"].nunique() < 2:
            continue
        model = _model().fit(train[cols], train["y"])
        majority = float(train["y"].mode()[0])
        hits += int((model.predict(test[cols]) == test["y"]).sum())
        base_hits += int((test["y"] == majority).sum())
        n += len(test)
    if n == 0:
        return {"accuracy": None, "baseline": None, "n_test": 0, "edge": False,
                "reason": "no testable blocks"}
    acc, base = hits / n, base_hits / n
    edge = acc >= base + EDGE_PP
    if acc > SUSPICIOUS_ACC:
        log.warning("ML accuracy %.1f%% is suspiciously high: check for look-ahead", 100 * acc)
    reason = (f"walk-forward accuracy {100 * acc:.1f}% vs baseline {100 * base:.1f}%: "
              + ("edge ≥ 2 pp, ML used" if edge else "no edge, ML weight 0 (FR-ML-04)"))
    return {"accuracy": acc, "baseline": base, "n_test": n, "edge": bool(edge), "reason": reason}


def train(frames: dict[str, pd.DataFrame], costs: dict, trade_value: float,
          today: dt.date, models_dir: str | Path = "models") -> dict[str, Any]:
    """Walk-forward metrics + final model on all labeled rows, saved with its date (FR-ML-05)."""
    data = dataset(frames, costs, trade_value)
    metrics = walk_forward(data)
    labeled = data[data["y"].notna()]
    model = _model().fit(labeled[feature_cols(data)], labeled["y"])
    version = f"ml_{today.isoformat()}"
    out = Path(models_dir)
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out / f"{version}.joblib")
    meta = metrics | {"version": version, "trained_on": today.isoformat(),
                      "rows": len(labeled), "features": feature_cols(data)}
    (out / f"{version}.json").write_text(json.dumps(meta, indent=2))
    return meta | {"model": model}


def load_or_train(frames: dict[str, pd.DataFrame], costs: dict, trade_value: float,
                  today: dt.date, models_dir: str | Path = "models",
                  force: bool = False, allow_train: bool = True) -> dict[str, Any]:
    """Reuse the newest model if under RETRAIN_DAYS old, else retrain (FR-ML-05).

    allow_train=False (on-demand runs on a few stocks, FR-UI-07): never train; newest saved
    model whatever its age, or {} = ML off. Training on a hand-picked subset would replace
    the watchlist model.
    """
    saved = sorted(Path(models_dir).glob("ml_*.json"))
    if saved and not force:
        meta = json.loads(saved[-1].read_text())
        age = (today - dt.date.fromisoformat(meta["trained_on"])).days
        if not allow_train or 0 <= age < RETRAIN_DAYS:
            return meta | {"model": joblib.load(saved[-1].with_suffix(".joblib"))}
    if not allow_train:
        return {}
    return train(frames, costs, trade_value, today, models_dir)


def scores(meta: dict[str, Any], frames: dict[str, pd.DataFrame]) -> dict[str, float | None]:
    """ML Score s = 2(p - 0.5) on each stock's latest row; None when no edge (FR-ML-04)."""
    if not meta.get("edge"):
        return {s: None for s in frames}
    out = {}
    for sym, df in frames.items():
        x = features(df).iloc[[-1]][meta["features"]]
        out[sym] = (None if x.isna().any(axis=None)
                    else float(2 * (meta["model"].predict_proba(x)[0, 1] - 0.5)))
    return out


def no_lookahead(feature_fn: Callable[[pd.DataFrame], pd.DataFrame], df: pd.DataFrame,
                 cut: int) -> bool:
    """NFR-05 check: features for rows < cut must not change when later rows are added."""
    return feature_fn(df.iloc[:cut]).equals(feature_fn(df).iloc[:cut])
