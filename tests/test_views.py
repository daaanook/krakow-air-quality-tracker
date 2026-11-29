"""Tests for the SQL views. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import views  # noqa: E402


def make_db(daily_values, extra_hours=0):
    """In-memory database: one complete day per value (24 equal hourly values) + some hours of an unfinished day."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE air_quality (time TEXT, pollutant TEXT, value REAL, unit TEXT, loaded_at TEXT)")
    rows = []
    for i, v in enumerate(daily_values, start=1):
        rows += [(f"2026-11-{i:02d} {h:02d}:00:00", "pm2_5", v, "x", "t") for h in range(24)]
    start = len(daily_values) + 1
    rows += [(f"2026-11-{start:02d} {h:02d}:00:00", "pm2_5", 999, "x", "t") for h in range(extra_hours)]
    conn.executemany("INSERT INTO air_quality VALUES (?,?,?,?,?)", rows)
    views.create_views(conn)
    return conn


def test_unfinished_day_is_not_in_daily_view():
    conn = make_db([10, 20, 30], extra_hours=5)
    days = [r[0] for r in conn.execute("SELECT day FROM daily_air ORDER BY day")]
    assert days == ["2026-11-01", "2026-11-02", "2026-11-03"]


def test_rolling_average_uses_current_and_six_previous_days():
    conn = make_db([10, 20, 30, 40, 50, 60, 70, 80])
    rows = dict((r[0], r[1:]) for r in conn.execute(
        "SELECT day, rolling_7d_avg, days_in_window FROM daily_air_rolling"))
    assert rows["2026-11-07"] == (40.0, 7)   # mean of 10..70
    assert rows["2026-11-08"] == (50.0, 7)   # mean of 20..80, day 1 has dropped out
    assert rows["2026-11-02"] == (15.0, 2)   # not enough days yet: only 2 are averaged


def test_creating_views_twice_is_safe():
    conn = make_db([10, 20])
    views.create_views(conn)
    assert len(views.latest_rows(conn)) == 2
