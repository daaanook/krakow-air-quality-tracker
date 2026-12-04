"""Day 20: compare Krakow and Warsaw (daily mean PM2.5 and PM10).

Needs the table city_air_quality (python3 src/cities.py --past-days 92).

Run from the project folder (with the virtual environment on):
    python3 src/compare_cities.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

from load import DB_PATH  # noqa: F401

WHO_PM25_DAILY = 15  # μg/m³, WHO guideline 2021 (24 h mean)
SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "city_daily.sql"

def fetch_daily(conn):
    """Daily means of all cities as a table with columns city, pollutant, day, avg_value."""
    rows = conn.execute(SQL_FILE.read_text(encoding="utf-8")).fetchall()
    df = pd.DataFrame(rows, columns=["city", "pollutant", "day", "avg_value"])
    df["day"] = pd.to_datetime(df["day"])
    return df


def pair_days(daily, pollutant, city_a="krakow", city_b="warsaw"):
    """One row per day that is complete in BOTH cities. Columns: the two cities."""
    part = daily[daily["pollutant"] == pollutant]
    wide = part.pivot(index="day", columns="city", values="avg_value")
    return wide[[city_a, city_b]].dropna()


def compare(paired, city_a="krakow", city_b="warsaw", threshold=WHO_PM25_DAILY):
    """Numbers for the comparison of two cities on the same days."""
    diff = paired[city_b] - paired[city_a]
    return {
        "days": len(paired),
        "first_day": paired.index.min().date().isoformat(),
        "last_day": paired.index.max().date().isoformat(),
        "mean_a": round(paired[city_a].mean(), 1),
        "mean_b": round(paired[city_b].mean(), 1),
        "mean_diff": round(diff.mean(), 1),          # city_b minus city_a
        "share_b_higher": round((diff > 0).mean() * 100),
        "correlation": round(paired[city_a].corr(paired[city_b]), 2),
        "above_a": int((paired[city_a] > threshold).sum()),
        "above_b": int((paired[city_b] > threshold).sum()),
    }


def monthly(paired, city_a="krakow", city_b="warsaw"):
    """Mean per calendar month and the number of days behind it."""
    grouped = paired.groupby(paired.index.to_period("M"))
    out = grouped[[city_a, city_b]].mean().round(1)
    out["days"] = grouped.size()
    return out
