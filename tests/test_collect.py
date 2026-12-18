"""Tests for src/collect.py. Run from the project folder:  python3 -m pytest"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cities  # noqa: E402
import collect  # noqa: E402
import load  # noqa: E402

PAYLOAD = {
    "hourly_units": {"time": "iso8601", "pm10": "μg/m³", "pm2_5": "μg/m³"},
    "hourly": {"time": ["2026-11-14T00:00", "2026-11-14T01:00"], "pm10": [30.0, 28.0], "pm2_5": [22.0, None]},
}


def test_empty_table_asks_for_the_default_number_of_days():
    conn = load.connect(":memory:")
    assert collect.city_days_to_fetch(conn, "krakow") == collect.DEFAULT_DAYS     # table does not exist at all
    conn.execute(cities.SCHEMA)
    assert collect.city_days_to_fetch(conn, "krakow") == collect.DEFAULT_DAYS     # table exists, no rows


def test_days_to_fetch_counts_from_the_newest_hour_of_that_city():
    conn = load.connect(":memory:")
    cities.load_city(conn, "krakow", PAYLOAD)                                     # newest hour: 2026-11-14
    assert collect.city_days_to_fetch(conn, "krakow", today=date(2026, 11, 14)) == 1
    assert collect.city_days_to_fetch(conn, "krakow", today=date(2026, 11, 17)) == 4
    assert collect.city_days_to_fetch(conn, "warsaw", today=date(2026, 11, 17)) == collect.DEFAULT_DAYS   # another city


def test_days_to_fetch_never_exceeds_what_the_api_allows():
    conn = load.connect(":memory:")
    cities.load_city(conn, "krakow", PAYLOAD)
    assert collect.city_days_to_fetch(conn, "krakow", today=date(2027, 6, 1)) == collect.MAX_DAYS


def test_update_city_loads_the_missing_days_and_repeats_safely(monkeypatch):
    requested = []
    monkeypatch.setattr(cities, "fetch_city", lambda city, days: requested.append((city, days)) or PAYLOAD)
    conn = load.connect(":memory:")
    assert collect.update_city(conn, "warsaw") == 3
    assert collect.update_city(conn, "warsaw") == 0
    assert requested[0] == ("warsaw", collect.DEFAULT_DAYS) and requested[1][1] <= collect.MAX_DAYS
