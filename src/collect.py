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


def steps(conn):
    """The three updates as (name, function without arguments)."""
    def air():
        return update_dataset("air quality", conn, "air_quality",
                              extract.fetch, extract.save_raw, transform.transform, load)

    def wx():
        return update_dataset("weather", conn, "weather",
                              weather.fetch, weather.save_raw, weather.transform_weather, weather.load_weather)

    result = [("air quality (Krakow)", air), ("weather (Krakow)", wx)]
    result += [(f"city table: {city}", lambda city=city: update_city(conn, city)) for city in cities.CITIES]
    return result


def run(all_steps):
    """Run every step. A failing step is logged and does not stop the others.

    Returns (new_rows_by_step, names_of_failed_steps).
    """
    new_rows, failed = {}, []
    for name, step in all_steps:
        try:
            new_rows[name] = step()
        except Exception:                  # one broken source must not stop the others
            log.exception("%s: FAILED", name)
            failed.append(name)
    return new_rows, failed


def setup_logging():
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_FILE, encoding="utf-8")],
    )


def main():
    setup_logging()
    log.info("Daily collection started")
    conn = connect(DB_PATH)
    conn.execute(weather.SCHEMA)
    try:
        new_rows, failed = run(steps(conn))
    finally:
        conn.close()
    for name, count in new_rows.items():
        log.info("%s: %d new row(s)", name, count)
    if failed:
        log.error("Daily collection finished with errors in: %s", ", ".join(failed))
        return 1
    log.info("Daily collection finished without errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
