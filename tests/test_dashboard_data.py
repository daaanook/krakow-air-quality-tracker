"""Tests for src/dashboard_data.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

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
