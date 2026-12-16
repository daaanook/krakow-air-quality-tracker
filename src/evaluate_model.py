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
from model import FEATURES, build_dataset, compare_on_test, fit_linear, predict, time_split, weather_daily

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
    # + 0.0 turns a rounded -0.0 into 0.0
    return {"gain": round(float(difference.mean()), 1) + 0.0, "low": round(float(low), 1) + 0.0, "high": round(float(high), 1) + 0.0}


def to_markdown(city, split_info, fixed, walk, gains):
    """Report text with the numbers of both tests. The reading of the numbers is written in the README."""
    lines = [
        f"# Model evaluation: {city.capitalize()}, tomorrow's daily mean PM2.5",
        "",
        "Features: today's PM2.5 and today's daily mean temperature, humidity and wind. "
        "All errors are in μg/m³ on days the models did not see when they were fitted.",
        "",
        f"## Test 1: one split ({split_info})",
        "",
        "| Forecast | Days | MAE | RMSE |",
        "|---|---|---|---|",
    ]
    for name, r in fixed.items():
        lines.append(f"| {name} | {r['days']} | {r['mae']} | {r['rmse']} |")
    lines += [
        "",
        f"## Test 2: walk-forward (every day is forecast by a model fitted on all earlier days, first {MIN_TRAIN_DAYS} days only for fitting)",
        "",
        "| Forecast | Days | MAE | RMSE | Days better than the baseline |",
        "|---|---|---|---|---|",
    ]
    for key, r in walk.items():
        better = "-" if r["better_than_baseline"] is None else f"{r['better_than_baseline']} %"
        lines.append(f"| {NAMES[key]} | {r['days']} | {r['mae']} | {r['rmse']} | {better} |")
    lines += [
        "",
        "Gain in MAE compared with the baseline (positive = the model is better), with a rough 95 % range from a block bootstrap:",
        "",
    ]
    for key, g in gains.items():
        lines.append(f"- {NAMES[key]}: {g['gain']} (range {g['low']} to {g['high']})")
    lines += [
        "",
        "If the range includes 0, the data do not show that the model is better than the baseline.",
        "Limits: one city, model data, weather only for part of the period, a few dozen days; days next to each other are not independent.",
        "",
    ]
    return "\n".join(lines)


def main(city="krakow"):
    conn = sqlite3.connect(DB_PATH)
    try:
        data = build_dataset(daily_series(conn, city), weather_daily(conn))
    finally:
        conn.close()
    if len(data) < MIN_TRAIN_DAYS + 10:
        print(f"Only {len(data)} usable days. Run: python3 src/weather.py --past-days 92  and  python3 src/cities.py --past-days 92")
        return
    train, test = time_split(data)
    info = f"{len(train)} training days up to {train.index.max():%Y-%m-%d}, {len(test)} test days {test.index.min():%Y-%m-%d} to {test.index.max():%Y-%m-%d}"
    fixed = compare_on_test(train, test)
    predictions = walk_forward(data)
    walk = summarize(predictions)
    gains = {key: bootstrap_gain(predictions, key) for key in ("linear_pm", "linear_weather")}
    text = to_markdown(city, info, fixed, walk, gains)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(text, encoding="utf-8")
    print(text)
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
