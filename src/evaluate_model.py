"""Day 27: honest comparison of the models with the baseline "tomorrow equals today".

One test period of 22 days is a small sample, so besides the fixed split this script uses a walk-forward test:
for every day from the 31st on, the model is fitted only on the days before it and then forecasts the next day.
It also asks how sure we can be that a difference in MAE is not just luck (block bootstrap).

Run from the project folder (with the virtual environment on):
    python3 src/evaluate_model.py
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import daily_series, evaluate
from load import DB_PATH
from model import FEATURES, build_dataset, fit_linear, predict, weather_daily

REPORT_PATH = Path("reports/model_evaluation.md")
MIN_TRAIN_DAYS = 30
NAMES = {
    "baseline": "Tomorrow = today (baseline)",
    "linear_pm": "Linear, today's PM2.5 only",
    "linear_weather": "Linear, PM2.5 + weather",
}


def walk_forward(data, min_train=MIN_TRAIN_DAYS):
    """Forecast every day after the first `min_train` days with a model fitted only on the days before it.

    Returns a table with the columns actual, baseline, linear_pm, linear_weather (one row per forecast day).
    """
    data = data.sort_index()
    rows = []
    for position in range(min_train, len(data)):
        train, today = data.iloc[:position], data.iloc[[position]]
        rows.append({
            "day": data.index[position],
            "actual": today["target"].iloc[0],
            "baseline": today["pm_today"].iloc[0],
            "linear_pm": predict(fit_linear(train, ["pm_today"]), today).iloc[0],
            "linear_weather": predict(fit_linear(train, FEATURES), today).iloc[0],
        })
    return pd.DataFrame(rows).set_index("day")


def summarize(predictions):
    """Error numbers of every forecast column, and on how many days it beat the baseline."""
    result = {}
    for key in NAMES:
        pairs = pd.DataFrame({"actual": predictions["actual"], "forecast": predictions[key]})
        numbers = evaluate(pairs)
        errors = (predictions["actual"] - predictions[key]).abs()
        baseline_errors = (predictions["actual"] - predictions["baseline"]).abs()
        numbers["better_than_baseline"] = None if key == "baseline" else round(float((errors < baseline_errors).mean()) * 100)
        result[key] = numbers
    return result


def bootstrap_gain(predictions, key, block=5, repeats=2000, seed=0):
    """How much smaller the MAE of `key` is than the baseline MAE (positive = the model is better), with a 95 % range.

    Days next to each other are similar, so whole blocks of days are resampled instead of single days.
    The range is a rough guide, not an exact probability.
    """
    errors_model = (predictions["actual"] - predictions[key]).abs().to_numpy()
    errors_base = (predictions["actual"] - predictions["baseline"]).abs().to_numpy()
    difference = errors_base - errors_model
    n = len(difference)
    rng = np.random.default_rng(seed)
    starts_count = int(np.ceil(n / block))
    gains = []
    for _ in range(repeats):
        starts = rng.integers(0, n - block + 1, size=starts_count)
        sample = np.concatenate([difference[s:s + block] for s in starts])[:n]
        gains.append(sample.mean())
    low, high = np.percentile(gains, [2.5, 97.5])
    return {"gain": round(float(difference.mean()), 1), "low": round(float(low), 1), "high": round(float(high), 1)}
