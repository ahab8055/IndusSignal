"""Tests for the ML factor. FR-ML-01..05, NFR-04, NFR-05."""

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from psxbot import ml_model as ml
from psxbot.config import load_config
from psxbot.synthetic import make_ohlcv

ROOT = Path(__file__).resolve().parent.parent
COSTS = load_config(ROOT / "config.yaml", ROOT / "none.yaml").costs
END = dt.date(2026, 12, 4)


@pytest.fixture(scope="module")
def frames():
    return {s: make_ohlcv(s, 450, end=END) for s in ("LUCK", "OGDC", "MEBL")}


def test_fr_ml_01_label_is_next_open_to_day5_close_after_costs():
    idx = pd.bdate_range("2026-01-01", periods=10)
    df = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0,
                       "volume": 1.0}, index=idx)
    df.loc[idx[5], "close"] = 100.5  # +0.5%: below ~0.6% round trip -> 0
    df.loc[idx[6], "close"] = 102.0  # +2%: beats costs -> 1
    lab = ml.labels(df, COSTS, 200_000)
    assert lab.y.iloc[0] == 0 and lab.y.iloc[1] == 1  # row D uses open D+1, close D+5
    assert lab.label_date.iloc[1] == idx[6]
    assert lab.y.iloc[-5:].isna().all()  # last 5 rows deliberately unlabeled


def test_nfr05_features_no_look_ahead(frames):
    assert ml.no_lookahead(ml.features, frames["LUCK"], 300)


def test_nfr05_deliberate_leak_is_caught(frames):
    def leaky(df):  # plants the future 5-day return as a feature
        return ml.features(df).assign(future=df["close"].shift(-5) / df["close"] - 1)
    assert not ml.no_lookahead(leaky, frames["LUCK"], 300)


def test_nfr05_leak_flagged_by_suspicious_accuracy(frames, caplog):
    data = ml.dataset(frames, COSTS, 200_000)
    data["leak"] = data["y"]  # label itself as a feature
    res = ml.walk_forward(data)
    assert res["accuracy"] > ml.SUSPICIOUS_ACC
    assert "suspiciously high" in caplog.text


def test_fr_ml_03_walk_forward_trains_only_on_known_labels(frames, monkeypatch):
    data = ml.dataset(frames, COSTS, 200_000)
    seen = []
    real_fit = ml.HistGradientBoostingClassifier.fit

    def spy(self, X, y):
        seen.append(X.index.get_level_values("date").max())
        return real_fit(self, X, y)

    monkeypatch.setattr(ml.HistGradientBoostingClassifier, "fit", spy)
    ml.walk_forward(data)
    dates = np.sort(data.index.get_level_values("date").unique())
    starts = [m.start_time for m in pd.PeriodIndex(dates[ml.MIN_TRAIN_DAYS:], freq="M").unique()]
    # last block (early Dec) has only the unlabeled final 5 days -> skipped, nothing to test
    assert len(seen) == len(starts) - 1 >= 3
    for last_train_date, start in zip(seen, starts, strict=False):
        # label of last train row known by its D+5 close, which is before block start
        assert last_train_date < start - pd.Timedelta(days=5)


def test_fr_ml_04_no_edge_on_random_walk(frames):
    res = ml.walk_forward(ml.dataset(frames, COSTS, 200_000))
    assert res["accuracy"] is not None and res["baseline"] is not None
    assert res["edge"] is False  # random walk has nothing to learn
    assert "ML weight 0" in res["reason"]


def test_fr_ml_04_scores_none_without_edge(frames):
    assert ml.scores({"edge": False}, frames) == {s: None for s in frames}


def test_fr_ml_04_scores_in_range_with_edge(frames, tmp_path):
    meta = ml.train(frames, COSTS, 200_000, END, tmp_path) | {"edge": True}
    out = ml.scores(meta, frames)
    assert all(-1 <= v <= 1 for v in out.values())


def test_fr_ml_05_saved_with_date_and_weekly_retrain_guard(frames, tmp_path, monkeypatch):
    meta = ml.train(frames, COSTS, 200_000, END, tmp_path)
    assert (tmp_path / "ml_2026-12-04.joblib").exists()
    saved = json.loads((tmp_path / "ml_2026-12-04.json").read_text())
    assert {"accuracy", "baseline", "edge", "version"} <= set(saved)
    assert meta["version"] == "ml_2026-12-04"

    calls = []
    monkeypatch.setattr(ml, "train", lambda *a, **k: calls.append(1) or {"version": "new"})
    assert ml.load_or_train(frames, COSTS, 200_000, END + dt.timedelta(days=6),
                            tmp_path)["version"] == "ml_2026-12-04"
    assert calls == []
    ml.load_or_train(frames, COSTS, 200_000, END + dt.timedelta(days=7), tmp_path)
    assert calls == [1]


def test_fr_ui_07_on_demand_run_never_trains(frames, tmp_path, monkeypatch):
    monkeypatch.setattr(ml, "train", lambda *a, **k: pytest.fail("trained"))
    assert ml.load_or_train(frames, COSTS, 200_000, END, tmp_path, allow_train=False) == {}
    monkeypatch.undo()
    ml.train(frames, COSTS, 200_000, END, tmp_path)
    monkeypatch.setattr(ml, "train", lambda *a, **k: pytest.fail("trained"))
    old = ml.load_or_train(frames, COSTS, 200_000, END + dt.timedelta(days=30), tmp_path,
                           allow_train=False)
    assert old["version"] == "ml_2026-12-04" and "model" in old  # stale model beats retraining
