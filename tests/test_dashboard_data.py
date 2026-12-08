"""Tests for src/dashboard_data.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cities  # noqa: E402
import dashboard_data as dd  # noqa: E402


def make_db(path, rows=()):
    conn = sqlite3.connect(path)
    conn.execute(cities.SCHEMA)
    conn.executemany("INSERT INTO city_air_quality VALUES (?, ?, ?, ?, 'x', 'now')", rows)
    conn.commit()
    conn.close()


def test_missing_database_gives_a_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError) as error:
        dd.open_readonly(tmp_path / "nothing.db")
    assert "backfill.py" in str(error.value)


def test_readonly_connection_cannot_write(tmp_path):
    db = tmp_path / "t.db"
    make_db(db)
    conn = dd.open_readonly(db)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("INSERT INTO city_air_quality VALUES ('a', 't', 'pm10', 1, 'x', 'now')")
    conn.close()


def test_list_cities_is_sorted_and_unique(tmp_path):
    db = tmp_path / "t.db"
    make_db(db, [("warsaw", "2026-11-01 00:00:00", "pm10", 5), ("krakow", "2026-11-01 00:00:00", "pm10", 6),
                 ("krakow", "2026-11-01 01:00:00", "pm10", 7)])
    conn = dd.open_readonly(db)
    assert dd.list_cities(conn) == ["krakow", "warsaw"]


def test_list_cities_without_the_table_is_empty():
    conn = sqlite3.connect(":memory:")
    assert dd.list_cities(conn) == []
    assert dd.coverage(conn).empty


def test_coverage_counts_rows_and_hours(tmp_path):
    db = tmp_path / "t.db"
    make_db(db, [("krakow", "2026-11-01 00:00:00", "pm10", 5), ("krakow", "2026-11-01 05:00:00", "pm10", 6)])
    table = dd.coverage(dd.open_readonly(db))
    row = table.iloc[0]
    assert (row["city"], row["pollutant"], row["rows"]) == ("krakow", "pm10", 2)
    assert row["first_hour"] == "2026-11-01 00:00:00" and row["last_hour"] == "2026-11-01 05:00:00"


def fill_hours(db, city, pollutant, count, start_value=1.0):
    rows = [(city, f"2026-11-{1 + h // 24:02d} {h % 24:02d}:00:00", pollutant, start_value + h) for h in range(count)]
    make_db(db, rows)


def test_last_hours_returns_the_newest_hours_oldest_first(tmp_path):
    db = tmp_path / "t.db"
    fill_hours(db, "krakow", "pm10", 30)
    df = dd.last_hours(dd.open_readonly(db), "krakow", "pm10", hours=24)
    assert len(df) == 24
    assert df["value"].iloc[0] == 7.0 and df["value"].iloc[-1] == 30.0   # hours 6..29
    assert df["time"].is_monotonic_increasing


def test_last_hours_ignores_other_cities_and_pollutants(tmp_path):
    db = tmp_path / "t.db"
    make_db(db, [("krakow", "2026-11-01 00:00:00", "pm10", 5), ("warsaw", "2026-11-01 00:00:00", "pm10", 6),
                 ("krakow", "2026-11-01 00:00:00", "pm2_5", 7)])
    df = dd.last_hours(dd.open_readonly(db), "krakow", "pm10")
    assert list(df["value"]) == [5.0]


def test_last_hours_for_unknown_city_is_empty(tmp_path):
    db = tmp_path / "t.db"
    fill_hours(db, "krakow", "pm10", 3)
    assert dd.last_hours(dd.open_readonly(db), "gdansk", "pm10").empty


def example_hours():
    times = pd.date_range("2026-11-01 00:00", periods=4, freq="h")
    return pd.DataFrame({"time": times, "value": [10.0, 40.0, 20.0, 30.0]})


def test_key_numbers():
    numbers = dd.key_numbers(example_hours(), "pm2_5")
    assert numbers["hours"] == 4
    assert numbers["latest"] == 30.0 and numbers["mean"] == 25.0
    assert numbers["peak"] == 40.0 and numbers["peak_time"] == pd.Timestamp("2026-11-01 01:00")
    assert numbers["guideline"] == 15 and numbers["mean_vs_guideline"] == 1.7   # 25 / 15


def test_key_numbers_use_the_guideline_of_the_pollutant():
    assert dd.key_numbers(example_hours(), "pm10")["guideline"] == 45


def test_key_numbers_of_an_empty_table_is_none():
    assert dd.key_numbers(pd.DataFrame({"time": [], "value": []}), "pm10") is None
