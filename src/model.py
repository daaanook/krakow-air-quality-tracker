"""Day 26: a simple model for tomorrow's daily mean PM2.5 in Krakow, using today's PM2.5 and today's weather.

Linear regression (least squares with numpy), a time-ordered split into train and test days.
Day 27 compares it with the baseline "tomorrow equals today" from forecast.py.

Run from the project folder (with the virtual environment on):
    python3 src/model.py
"""
import sqlite3

import numpy as np
import pandas as pd

from forecast import daily_series, evaluate
from load import DB_PATH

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


def compare_on_test(train, test):
    """Error numbers on the test days for three forecasts: yesterday's rule, a line on PM2.5 only, a line with weather."""
    candidates = {
        "Tomorrow = today (baseline)": test["pm_today"],
        "Linear, today's PM2.5 only": predict(fit_linear(train, ["pm_today"]), test),
        "Linear, PM2.5 + weather": predict(fit_linear(train), test),
    }
    results = {}
    for name, forecast_values in candidates.items():
        pairs = pd.DataFrame({"actual": test["target"], "forecast": forecast_values})
        results[name] = evaluate(pairs)
    return results


def main(city="krakow"):
    conn = sqlite3.connect(DB_PATH)
    try:
        data = build_dataset(daily_series(conn, city), weather_daily(conn))
    finally:
        conn.close()
    if len(data) < 20:
        print(f"Only {len(data)} usable days. Run: python3 src/weather.py --past-days 92  and  python3 src/cities.py --past-days 92")
        return
    train, test = time_split(data)
    print(f"{city.capitalize()}: {len(train)} training days ({train.index.min():%Y-%m-%d} to {train.index.max():%Y-%m-%d}), "
          f"{len(test)} test days ({test.index.min():%Y-%m-%d} to {test.index.max():%Y-%m-%d})")
    fitted = fit_linear(train)
    print("Coefficients (μg/m³ of tomorrow's PM2.5 per unit of the feature):")
    for name, value in zip(fitted["features"], fitted["coefficients"]):
        print(f"   {name}: {value:.3f}")
    print(f"   intercept: {fitted['intercept']:.2f}")
    print()
    print("Errors on the test days (MAE, RMSE in μg/m³):")
    for name, r in compare_on_test(train, test).items():
        print(f"   {name}: MAE {r['mae']}, RMSE {r['rmse']}  ({r['days']} days)")


if __name__ == "__main__":
    main()
