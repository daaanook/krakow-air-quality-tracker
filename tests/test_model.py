"""Tests for src/model.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import model  # noqa: E402
import weather  # noqa: E402


def weather_conn(days):
    """days = list of (day, hours, temperature). Humidity and wind are constants (80 and 3)."""
    conn = sqlite3.connect(":memory:")
    conn.execute(weather.SCHEMA)
    for day, hours, temp in days:
        for h in range(hours):
            for variable, value in (("temperature_2m", temp), ("relative_humidity_2m", 80.0), ("wind_speed_10m", 3.0)):
                conn.execute("INSERT INTO weather VALUES (?, ?, ?, 'x', 'now')", (f"{day} {h:02d}:00:00", variable, value))
    return conn


def index(*days):
    return pd.to_datetime(list(days))


def test_weather_daily_uses_complete_days_only():
    conn = weather_conn([("2026-11-01", 24, 5.0), ("2026-11-02", 23, 9.0)])
    daily = model.weather_daily(conn)
    assert list(daily.index.strftime("%m-%d")) == ["11-01"]
    assert list(daily.columns) == model.WEATHER_VARIABLES
    assert daily.iloc[0]["temperature_2m"] == 5.0


def test_dataset_has_today_as_features_and_tomorrow_as_target():
    pm = pd.Series([10.0, 20.0, 30.0], index=index("2026-11-01", "2026-11-02", "2026-11-03"))
    w = pd.DataFrame({"temperature_2m": [1.0, 2.0, 3.0], "relative_humidity_2m": 80.0, "wind_speed_10m": 3.0},
                     index=pm.index)
    data = model.build_dataset(pm, w)
    assert list(data["pm_today"]) == [10.0, 20.0]
    assert list(data["target"]) == [20.0, 30.0]
    assert list(data["temperature_2m"]) == [1.0, 2.0]


def test_dataset_drops_days_without_weather_or_without_tomorrow():
    pm = pd.Series([10.0, 20.0, 30.0, 40.0], index=index("2026-11-01", "2026-11-02", "2026-11-03", "2026-11-05"))
    w = pd.DataFrame({"temperature_2m": 1.0, "relative_humidity_2m": 80.0, "wind_speed_10m": 3.0},
                     index=index("2026-11-01", "2026-11-03", "2026-11-05"))     # no weather on 11-02
    data = model.build_dataset(pm, w)
    assert list(data.index.strftime("%m-%d")) == ["11-01"]   # 11-03 has no tomorrow (11-04 missing); 11-05 neither


def numbered(n):
    index_ = pd.date_range("2026-11-01", periods=n, freq="D")
    return pd.DataFrame({"pm_today": np.arange(n, dtype=float), "temperature_2m": 0.0,
                         "relative_humidity_2m": 0.0, "wind_speed_10m": 0.0, "target": np.arange(n, dtype=float) + 1}, index=index_)


def test_time_split_keeps_the_order_and_the_test_days_are_the_latest():
    train, test = model.time_split(numbered(10), test_share=0.3)
    assert len(train) == 7 and len(test) == 3
    assert train.index.max() < test.index.min()


def test_time_split_with_unsorted_data_still_puts_the_latest_days_in_test():
    data = numbered(10).sample(frac=1, random_state=1)
    train, test = model.time_split(data, test_share=0.2)
    assert list(test.index.strftime("%d")) == ["09", "10"]


def test_linear_fit_finds_an_exact_rule():
    data = numbered(20)
    data["temperature_2m"] = np.arange(20, dtype=float) % 5
    data["target"] = 3.0 + 2.0 * data["pm_today"] - 1.5 * data["temperature_2m"]
    fitted = model.fit_linear(data)
    assert fitted["intercept"] == pytest.approx(3.0)
    assert fitted["coefficients"][0] == pytest.approx(2.0) and fitted["coefficients"][1] == pytest.approx(-1.5)
    assert model.predict(fitted, data).tolist() == pytest.approx(data["target"].tolist())


def test_predict_uses_the_features_of_the_fit():
    fitted = {"features": ["pm_today"], "intercept": 1.0, "coefficients": [0.5]}
    assert model.predict(fitted, numbered(3)).tolist() == [1.0, 1.5, 2.0]
