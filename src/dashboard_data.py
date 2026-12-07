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
