"""Day 22: functions that read the database for the dashboard (no Streamlit here, so they are easy to test)."""
import sqlite3
from pathlib import Path

import pandas as pd

DB_FILE = Path(__file__).resolve().parent.parent / "data" / "air_quality.db"


def open_readonly(db_file=DB_FILE):
    """Open the database for reading only, so the dashboard can never change the data."""
    db_file = Path(db_file)
    if not db_file.exists():
        raise FileNotFoundError(f"{db_file} not found. Run: python3 src/backfill.py and python3 src/cities.py --past-days 92")
    return sqlite3.connect(f"file:{db_file}?mode=ro", uri=True)


def list_cities(conn):
    """Names of the cities in city_air_quality, sorted. Empty list if the table does not exist yet."""
    try:
        rows = conn.execute("SELECT DISTINCT city FROM city_air_quality ORDER BY city").fetchall()
    except sqlite3.OperationalError:
        return []
    return [city for (city,) in rows]


def coverage(conn):
    """What the database holds: rows, first hour and last hour per city and pollutant."""
    try:
        rows = conn.execute(
            "SELECT city, pollutant, COUNT(*), MIN(time), MAX(time) FROM city_air_quality "
            "GROUP BY city, pollutant ORDER BY city, pollutant"
        ).fetchall()
    except sqlite3.OperationalError:
        rows = []
    return pd.DataFrame(rows, columns=["city", "pollutant", "rows", "first_hour", "last_hour"])


POLLUTANTS = {"pm2_5": "PM2.5", "pm10": "PM10"}
# WHO 2021 guideline for 24-hour means, μg/m³ (see "Sources of the thresholds" in the README)
WHO_24H = {"pm2_5": 15, "pm10": 45}


def last_hours(conn, city, pollutant, hours=24):
    """The newest `hours` hourly values of a city, oldest first. Columns: time (datetime), value.

    "Last" means the newest hours in the database, which are not always the hours of today.
    """
    rows = conn.execute(
        "SELECT time, value FROM city_air_quality WHERE city = ? AND pollutant = ? "
        "ORDER BY time DESC LIMIT ?",
        (city, pollutant, hours),
    ).fetchall()
    df = pd.DataFrame(rows, columns=["time", "value"])
    df["time"] = pd.to_datetime(df["time"])
    return df.sort_values("time").reset_index(drop=True)


def key_numbers(df, pollutant):
    """Key numbers of a table from last_hours(). Returns None for an empty table."""
    if df.empty:
        return None
    peak = df.loc[df["value"].idxmax()]
    guideline = WHO_24H[pollutant]
    mean = df["value"].mean()
    return {
        "hours": len(df),
        "latest_time": df["time"].iloc[-1],
        "latest": round(df["value"].iloc[-1], 1),
        "mean": round(mean, 1),
        "peak": round(peak["value"], 1),
        "peak_time": peak["time"],
        "guideline": guideline,
        "mean_vs_guideline": round(mean / guideline, 1),   # 2.0 = twice the WHO 24-hour guideline
    }


def date_bounds(conn):
    """First and last day (datetime.date) in city_air_quality, or None if the table is empty."""
    try:
        first, last = conn.execute("SELECT MIN(date(time)), MAX(date(time)) FROM city_air_quality").fetchone()
    except sqlite3.OperationalError:
        return None
    if first is None:
        return None
    return pd.Timestamp(first).date(), pd.Timestamp(last).date()


def daily_means(conn, cities, pollutant, start, end):
    """Daily mean of the selected cities between two dates (both included). Complete days only (24 values).

    Columns: day (datetime), city, value. No cities selected gives an empty table.
    """
    columns = ["day", "city", "value"]
    if not cities:
        return pd.DataFrame(columns=columns)
    marks = ",".join("?" for _ in cities)
    rows = conn.execute(
        f"SELECT date(time), city, AVG(value) FROM city_air_quality "
        f"WHERE pollutant = ? AND city IN ({marks}) AND date(time) BETWEEN ? AND ? "
        f"GROUP BY date(time), city HAVING COUNT(*) = 24 ORDER BY date(time), city",
        [pollutant, *cities, str(start), str(end)],
    ).fetchall()
    df = pd.DataFrame(rows, columns=columns)
    df["day"] = pd.to_datetime(df["day"])
    return df
