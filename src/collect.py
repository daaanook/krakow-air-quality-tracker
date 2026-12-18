"""Day 28: one command for the daily collection. A scheduler (launchd on macOS) runs it every day.

It updates three datasets, downloading only what is missing:
  1. air quality for Krakow (table air_quality)
  2. weather for Krakow (table weather)
  3. air quality for every city (table city_air_quality), which the dashboard reads

If one dataset fails (for example the API is down), the others are still updated, the error goes to the log
and the exit code is 1, so a failed run is not silent.

Run from the project folder (with the virtual environment on):
    python3 src/collect.py

Writes a log to the console and to logs/collect.log.
"""
import logging
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

import cities
import extract
import transform
import weather
from load import DB_PATH, connect, load
from update import DEFAULT_DAYS, MAX_DAYS, update_dataset

log = logging.getLogger(__name__)

LOG_FILE = Path("logs/collect.log")


def city_days_to_fetch(conn, city, today=None):
    """How many past_days to request for one city so that nothing is missing (the newest day is fetched again)."""
    today = today or date.today()
    try:
        latest = conn.execute("SELECT MAX(time) FROM city_air_quality WHERE city = ?", (city,)).fetchone()[0]
    except sqlite3.OperationalError:       # the table does not exist yet
        latest = None
    if latest is None:
        return DEFAULT_DAYS
    latest_day = datetime.strptime(latest[:10], "%Y-%m-%d").date()
    return max(1, min((today - latest_day).days + 1, MAX_DAYS))


def update_city(conn, city):
    """Download the missing days of one city and load them. Returns the number of new rows."""
    days = city_days_to_fetch(conn, city)
    log.info("%s: requesting the last %d day(s)", city, days)
    new_rows = cities.load_city(conn, city, cities.fetch_city(city, days))
    log.info("%s: %d new row(s) in city_air_quality", city, new_rows)
    return new_rows
