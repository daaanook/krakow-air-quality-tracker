"""Tests for src/worst_days.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import worst_days  # noqa: E402


def make_db(pm_by_day, weather_days):
    """pm_by_day: list of daily PM2.5 values (one complete day each). weather_days: set of day numbers with complete weather."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE air_quality (time TEXT, pollutant TEXT, value REAL, unit TEXT, loaded_at TEXT)")
    conn.execute("CREATE TABLE weather (time TEXT, variable TEXT, value REAL, unit TEXT, loaded_at TEXT)")
    for d, v in enumerate(pm_by_day, start=1):
        conn.executemany("INSERT INTO air_quality VALUES (?,?,?,?,?)",
                         [(f"2026-11-{d:02d} {h:02d}:00:00", "pm2_5", v, "x", "t") for h in range(24)])
        if d in weather_days:
            for variable, value in (("temperature_2m", d), ("wind_speed_10m", 10 - d), ("relative_humidity_2m", 50 + d)):
                conn.executemany("INSERT INTO weather VALUES (?,?,?,?,?)",
                                 [(f"2026-11-{d:02d} {h:02d}:00:00", variable, value, "x", "t") for h in range(24)])
    return conn


def test_returns_ten_highest_days_in_descending_order():
    conn = make_db(list(range(10, 22)), weather_days=set(range(1, 13)))  # 12 days, values 10..21
    worst, _ = worst_days.fetch(conn)
    assert len(worst) == 10
    assert [r[1] for r in worst] == [21, 20, 19, 18, 17, 16, 15, 14, 13, 12]


def test_weather_is_joined_by_day_and_missing_weather_is_none():
    conn = make_db([10, 50, 30], weather_days={2})          # day 2 is the worst and has weather
    worst, _ = worst_days.fetch(conn)
    day2 = next(r for r in worst if r[0] == "2026-11-02")
    assert day2[2:] == (2.0, 8.0, 52.0)                     # temperature, wind, humidity
    day3 = next(r for r in worst if r[0] == "2026-11-03")
    assert day3[2:] == (None, None, None)


def test_all_days_average_uses_only_days_with_weather():
    conn = make_db([10, 20, 90], weather_days={1, 2})        # day 3 has no weather
    _, average = worst_days.fetch(conn)
    assert average[0] == 15.0 and average[4] == 2            # mean PM2.5 of days 1 and 2, number of days


def test_markdown_shows_dash_for_missing_weather():
    text = worst_days.to_markdown([("2026-11-03", 30.0, None, None, None)], (15.0, 1.0, 2.0, 3.0, 2))
    assert "| 2026-11-03 | 30 | - | - | - |" in text
