"""Day 25: baseline forecast "tomorrow equals today" for the daily mean PM2.5, and its error.

A forecast model is only worth something if it beats this simple rule, so it comes first.

Run from the project folder (with the virtual environment on):
    python3 src/forecast.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

from load import DB_PATH

WHO_24H_PM25 = 15  # μg/m³, WHO guideline 2021 (24 h mean)
REPORT_PATH = Path("reports/baseline_forecast.md")
CITIES = ["krakow", "warsaw"]


def daily_series(conn, city, pollutant="pm2_5"):
    """Daily means of one city as a Series indexed by day. Complete days only (24 hourly values)."""
    rows = conn.execute(
        "SELECT date(time), AVG(value) FROM city_air_quality WHERE city = ? AND pollutant = ? "
        "GROUP BY date(time) HAVING COUNT(*) = 24 ORDER BY date(time)",
        (city, pollutant),
    ).fetchall()
    series = pd.Series(
        [value for _, value in rows], index=pd.to_datetime([day for day, _ in rows]), name=city, dtype=float
    )
    series.index.name = "day"
    return series


def persistence_pairs(series):
    """For every day that has a complete previous day: the actual value and the forecast (= yesterday's value).

    A missing day in the middle removes the pair on both sides, because yesterday is matched by date, not by position.
    """
    pairs = pd.DataFrame({"actual": series, "forecast": series.shift(1, freq="D")})
    return pairs.dropna()


def mae(actual, forecast):
    """Mean absolute error: the average size of the mistake, in μg/m³."""
    return float((actual - forecast).abs().mean())


def rmse(actual, forecast):
    """Root mean squared error: like MAE, but big mistakes count more."""
    return float(((actual - forecast) ** 2).mean() ** 0.5)


def threshold_accuracy(actual, forecast, threshold=WHO_24H_PM25):
    """Share of days (0-1) on which the forecast was on the right side of the guideline."""
    return float(((actual > threshold) == (forecast > threshold)).mean())


def evaluate(pairs):
    """All error numbers for a table with the columns actual and forecast."""
    actual, predicted = pairs["actual"], pairs["forecast"]
    return {
        "days": len(pairs),
        "mean_actual": round(float(actual.mean()), 1),
        "mae": round(mae(actual, predicted), 1),
        "rmse": round(rmse(actual, predicted), 1),
        "mae_share": round(mae(actual, predicted) / float(actual.mean()) * 100),   # % of the average level
        "threshold_accuracy": round(threshold_accuracy(actual, predicted) * 100),
    }


def to_markdown(results, first_day, last_day):
    """Report text. results = {city: evaluate(...)}."""
    lines = [
        "# Baseline forecast: tomorrow equals today",
        "",
        "Forecast of the daily mean PM2.5 for the next day = the daily mean of today. "
        f"Days with a complete previous day, {first_day} to {last_day}.",
        "",
        "| City | Days | Mean PM2.5 | MAE | RMSE | MAE as % of the mean | Right side of the WHO guideline (15) |",
        "|---|---|---|---|---|---|---|",
    ]
    for city, r in results.items():
        lines.append(
            f"| {city.capitalize()} | {r['days']} | {r['mean_actual']} | {r['mae']} | {r['rmse']} | "
            f"{r['mae_share']} % | {r['threshold_accuracy']} % |"
        )
    lines += [
        "",
        "MAE and RMSE are in μg/m³. A model is useful only if it makes smaller errors than this rule on the same days.",
        "Model data (Open-Meteo / CAMS), one point per city; about three months of days.",
        "",
    ]
    return "\n".join(lines)


def main():
    conn = sqlite3.connect(DB_PATH)
    try:
        results, days = {}, []
        for city in CITIES:
            pairs = persistence_pairs(daily_series(conn, city))
            if pairs.empty:
                print(f"No days for {city}. Run: python3 src/cities.py --past-days 92")
                continue
            results[city] = evaluate(pairs)
            days += [pairs.index.min(), pairs.index.max()]
    finally:
        conn.close()
    if not results:
        return
    text = to_markdown(results, min(days).date().isoformat(), max(days).date().isoformat())
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(text, encoding="utf-8")
    print(text)
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
