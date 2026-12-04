"""Day 20: compare Krakow and Warsaw (daily mean PM2.5 and PM10).

Needs the table city_air_quality (python3 src/cities.py --past-days 92).

Run from the project folder (with the virtual environment on):
    python3 src/compare_cities.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

from load import DB_PATH  # noqa: F401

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
