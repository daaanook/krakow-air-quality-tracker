"""Day 19: air quality for several cities (for the comparison with Krakow).

The original table air_quality holds Krakow only. The table city_air_quality holds any city,
Krakow included, so the cities can be compared with one simple SQL query.

Run from the project folder (with the virtual environment on):
    python3 src/cities.py --past-days 92
"""
import argparse
import logging
from datetime import datetime

from extract import POLLUTANTS, URL
from http_utils import get_json
from load import DB_PATH, connect
from transform import transform

log = logging.getLogger(__name__)

CITIES = {
    "krakow": {"latitude": 50.0647, "longitude": 19.9450},
    "warsaw": {"latitude": 52.2297, "longitude": 21.0122},
}


def build_params(city, past_days):
    """Query parameters for one city (both cities are in the same time zone)."""
    return {
        **CITIES[city],
        "hourly": ",".join(POLLUTANTS),
        "past_days": past_days,
        "forecast_days": 1,
        "timezone": "Europe/Warsaw",
    }


def fetch_city(city, past_days=7, timeout=30):
    """Download the air quality data of one city and return it as a Python dictionary."""
    return get_json(URL, build_params(city, past_days), timeout=timeout)


SCHEMA = """
CREATE TABLE IF NOT EXISTS city_air_quality (
    city      TEXT NOT NULL,      -- 'krakow', 'warsaw', ...
    time      TEXT NOT NULL,      -- local time of the hour, 'YYYY-MM-DD HH:MM:SS'
    pollutant TEXT NOT NULL,      -- 'pm10' or 'pm2_5'
    value     REAL NOT NULL,
    unit      TEXT,
    loaded_at TEXT NOT NULL,
    PRIMARY KEY (city, time, pollutant)
);
"""


def load_city(conn, city, payload):
    """Clean one API answer and write it to city_air_quality. Returns the number of NEW rows.

    The same hour of the same city is replaced, not duplicated, so repeated runs are safe.
    """
    conn.execute(SCHEMA)
    df = transform(payload)  # the same cleaning as for Krakow: types, missing values, negatives, duplicates
    if df.empty:
        return 0
    before = conn.execute("SELECT COUNT(*) FROM city_air_quality").fetchone()[0]
    loaded_at = datetime.now().isoformat(timespec="seconds")
    rows = [
        (city, t.strftime("%Y-%m-%d %H:%M:%S"), pollutant, float(value), unit, loaded_at)
        for t, pollutant, value, unit in df[["time", "pollutant", "value", "unit"]].itertuples(index=False)
    ]
    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO city_air_quality (city, time, pollutant, value, unit, loaded_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            rows,
        )
    after = conn.execute("SELECT COUNT(*) FROM city_air_quality").fetchone()[0]
    return after - before


def summary(conn):
    """Rows, first and last hour for every city and pollutant."""
    return conn.execute(
        "SELECT city, pollutant, COUNT(*), MIN(time), MAX(time) FROM city_air_quality "
        "GROUP BY city, pollutant ORDER BY city, pollutant"
    ).fetchall()


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Download air quality data for all cities")
    parser.add_argument("--past-days", type=int, default=7)
    args = parser.parse_args(argv)

    conn = connect(DB_PATH)
    try:
        for city in CITIES:
            payload = fetch_city(city, args.past_days)
            new_rows = load_city(conn, city, payload)
            log.info("%s: %d new row(s)", city, new_rows)
        print("What the table city_air_quality holds (city, pollutant, rows, first hour, last hour):")
        for row in summary(conn):
            print("  ", row)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
