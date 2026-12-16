"""Tests for src/evaluate_model.py. Run from the project folder:  python3 -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import evaluate_model as ev  # noqa: E402


def dataset(n=60, rule=lambda pm: 2.0 * pm + 1.0):
    pm = np.arange(n, dtype=float) % 7 + 1
    index = pd.date_range("2026-10-01", periods=n, freq="D")
    return pd.DataFrame({"pm_today": pm, "temperature_2m": 0.0, "relative_humidity_2m": 0.0,
                         "wind_speed_10m": 0.0, "target": rule(pm)}, index=index)


def test_walk_forward_forecasts_only_days_after_the_minimum_training_period():
    predictions = ev.walk_forward(dataset(40), min_train=30)
    assert len(predictions) == 10
    assert predictions.index.min() == pd.Timestamp("2026-10-01") + pd.Timedelta(days=30)


def test_walk_forward_never_uses_the_future():
    data = dataset(40)
    changed = data.copy()
    changed.iloc[-1, changed.columns.get_loc("target")] = 1000.0     # the last day's answer changes...
    a, b = ev.walk_forward(data, 30), ev.walk_forward(changed, 30)
    assert a.iloc[:-1]["linear_pm"].tolist() == pytest.approx(b.iloc[:-1]["linear_pm"].tolist())   # ...earlier forecasts do not


def test_walk_forward_finds_an_exact_rule():
    predictions = ev.walk_forward(dataset(50), 30)
    assert (predictions["actual"] - predictions["linear_pm"]).abs().max() < 1e-6


def test_summary_counts_days_better_than_the_baseline():
    summary = ev.summarize(ev.walk_forward(dataset(50), 30))
    assert summary["linear_pm"]["mae"] == 0
    assert summary["linear_pm"]["better_than_baseline"] == 100
    assert summary["baseline"]["better_than_baseline"] is None


def test_bootstrap_gain_is_positive_for_a_clearly_better_model():
    predictions = ev.walk_forward(dataset(80), 30)
    gain = ev.bootstrap_gain(predictions, "linear_pm", repeats=200)
    assert gain["gain"] > 0 and gain["low"] > 0 and gain["low"] <= gain["gain"] <= gain["high"]


def test_bootstrap_gain_includes_zero_for_a_useless_change():
    index = pd.date_range("2026-10-01", periods=40, freq="D")
    rng = np.random.default_rng(3)
    base = rng.normal(20, 5, 40)
    predictions = pd.DataFrame({"actual": rng.normal(20, 5, 40), "baseline": base,
                                "linear_pm": base + rng.normal(0, 0.5, 40)}, index=index)
    gain = ev.bootstrap_gain(predictions, "linear_pm", repeats=200)
    assert gain["low"] < 0 < gain["high"]


def test_main_writes_the_report_or_prints_a_hint(tmp_path, monkeypatch, capsys):
    import cities
    import weather
    db = tmp_path / "t.db"
    conn = cities.connect(db)
    conn.execute(cities.SCHEMA)
    conn.execute(weather.SCHEMA)
    conn.commit()
    conn.close()
    monkeypatch.setattr(ev, "DB_PATH", db)
    monkeypatch.setattr(ev, "REPORT_PATH", tmp_path / "report.md")
    ev.main()
    assert "Only 0 usable days" in capsys.readouterr().out
    assert not (tmp_path / "report.md").exists()


def test_markdown_has_both_tests_and_the_bootstrap_range():
    predictions = ev.walk_forward(dataset(60), 30)
    walk = ev.summarize(predictions)
    gains = {"linear_pm": ev.bootstrap_gain(predictions, "linear_pm", repeats=100)}
    fixed = {"Tomorrow = today (baseline)": walk["baseline"]}
    text = ev.to_markdown("krakow", "30 training days", fixed, walk, gains)
    assert "## Test 1" in text and "## Test 2" in text and "range" in text and "includes 0" in text
