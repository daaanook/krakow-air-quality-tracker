"""Day 26: a simple model for tomorrow's daily mean PM2.5 in Krakow, using today's PM2.5 and today's weather.

Linear regression (least squares with numpy), a time-ordered split into train and test days.
Day 27 compares it with the baseline "tomorrow equals today" from forecast.py.

Run from the project folder (with the virtual environment on):
    python3 src/model.py
"""
import sqlite3

import numpy as np
import pandas as pd

from forecast import daily_series

WEATHER_VARIABLES = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m"]
FEATURES = ["pm_today", *WEATHER_VARIABLES]


def weather_daily(conn):
    """Daily means of the weather variables as a table indexed by day. Complete days only (24 values)."""
    rows = conn.execute(
        "SELECT date(time), variable, AVG(value) FROM weather GROUP BY date(time), variable HAVING COUNT(*) = 24"
    ).fetchall()
    df = pd.DataFrame(rows, columns=["day", "variable", "value"])
    df["day"] = pd.to_datetime(df["day"])
    wide = df.pivot(index="day", columns="variable", values="value")
    return wide.reindex(columns=WEATHER_VARIABLES).dropna()


def build_dataset(pm, weather):
    """One row per day t: today's PM2.5 and weather (features) and tomorrow's PM2.5 (target).

    Only days where today's PM2.5, today's weather and tomorrow's PM2.5 are all available (matched by date).
    """
    data = weather.copy()
    data.insert(0, "pm_today", pm)
    data["target"] = pm.shift(-1, freq="D")      # the value of day t+1 written on day t
    return data.dropna()


def time_split(data, test_share=0.3):
    """Train on the earlier days, test on the later days. No shuffling: the model must not see the future."""
    data = data.sort_index()
    n_test = max(1, round(len(data) * test_share))
    return data.iloc[:-n_test], data.iloc[-n_test:]


def fit_linear(train, features=FEATURES):
    """Least squares fit of target = intercept + sum(coefficient * feature). Returns a dict with the numbers."""
    x = np.column_stack([np.ones(len(train)), train[features].to_numpy(dtype=float)])
    coefficients, *_ = np.linalg.lstsq(x, train["target"].to_numpy(dtype=float), rcond=None)
    return {"features": list(features), "intercept": float(coefficients[0]), "coefficients": coefficients[1:].tolist()}


def predict(fitted, data):
    """Forecast for every row of `data`."""
    x = data[fitted["features"]].to_numpy(dtype=float)
    return pd.Series(fitted["intercept"] + x @ np.array(fitted["coefficients"]), index=data.index)
