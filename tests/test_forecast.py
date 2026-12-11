"""Tests for src/forecast.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cities  # noqa: E402
import forecast  # noqa: E402


def make_conn(days):
    """days = list of (city, day, value, hours). Writes `hours` hourly rows with the same value for each day."""
    conn = sqlite3.connect(":memory:")
    conn.execute(cities.SCHEMA)
    for city, day, value, hours in days:
        for h in range(hours):
            conn.execute("INSERT INTO city_air_quality VALUES (?, ?, 'pm2_5', ?, 'x', 'now')",
                         (city, f"{day} {h:02d}:00:00", value))
    return conn


def test_daily_series_uses_complete_days_of_one_city_only():
    conn = make_conn([("krakow", "2026-11-01", 10, 24), ("krakow", "2026-11-02", 99, 23),
                      ("warsaw", "2026-11-01", 5, 24)])
    series = forecast.daily_series(conn, "krakow")
    assert list(series) == [10.0] and series.index[0] == pd.Timestamp("2026-11-01")


def test_tomorrow_equals_today():
    series = pd.Series([10.0, 30.0, 20.0], index=pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-03"]))
    pairs = forecast.persistence_pairs(series)
    assert list(pairs["actual"]) == [30.0, 20.0]
    assert list(pairs["forecast"]) == [10.0, 30.0]


def test_a_gap_removes_the_pairs_around_it():
    series = pd.Series([10.0, 30.0, 20.0, 25.0],
                       index=pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-04", "2026-11-05"]))
    pairs = forecast.persistence_pairs(series)
    assert list(pairs.index.strftime("%m-%d")) == ["11-02", "11-05"]   # 11-03 is missing, so 11-04 has no yesterday


def example_pairs():
    return pd.DataFrame({"actual": [10.0, 20.0, 30.0, 10.0], "forecast": [20.0, 20.0, 10.0, 20.0]})


def test_mae_and_rmse():
    pairs = example_pairs()          # errors: 10, 0, 20, 10
    assert forecast.mae(pairs["actual"], pairs["forecast"]) == 10.0
    assert forecast.rmse(pairs["actual"], pairs["forecast"]) == pytest.approx((600 / 4) ** 0.5)   # sqrt(150)


def test_perfect_forecast_has_no_error():
    pairs = pd.DataFrame({"actual": [5.0, 25.0], "forecast": [5.0, 25.0]})
    result = forecast.evaluate(pairs)
    assert result["mae"] == 0 and result["rmse"] == 0 and result["threshold_accuracy"] == 100


def test_threshold_accuracy_counts_days_on_the_right_side():
    pairs = example_pairs()   # guideline 15; actual: below, above, above, below; forecast: above, above, below, above
    assert forecast.threshold_accuracy(pairs["actual"], pairs["forecast"]) == 0.25


def test_evaluate_numbers():
    result = forecast.evaluate(example_pairs())
    assert result == {"days": 4, "mean_actual": 17.5, "mae": 10.0, "rmse": 12.2, "mae_share": 57, "threshold_accuracy": 25}
