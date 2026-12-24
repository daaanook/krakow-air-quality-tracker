"""Tests for src/dashboard_data.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

import datetime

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


def fill_days(db, spec):
    """spec = list of (city, day, value, hours): writes `hours` hourly rows with the same value."""
    rows = [(city, f"{day} {h:02d}:00:00", "pm2_5", value) for city, day, value, hours in spec for h in range(hours)]
    make_db(db, rows)


def test_date_bounds(tmp_path):
    db = tmp_path / "t.db"
    fill_days(db, [("krakow", "2026-11-03", 10, 24), ("warsaw", "2026-11-09", 10, 5)])
    assert dd.date_bounds(dd.open_readonly(db)) == (datetime.date(2026, 11, 3), datetime.date(2026, 11, 9))


def test_date_bounds_of_an_empty_table_is_none(tmp_path):
    db = tmp_path / "t.db"
    make_db(db)
    assert dd.date_bounds(dd.open_readonly(db)) is None
    assert dd.date_bounds(sqlite3.connect(":memory:")) is None


def test_daily_means_filter_by_date_and_city(tmp_path):
    db = tmp_path / "t.db"
    fill_days(db, [("krakow", "2026-11-01", 10, 24), ("krakow", "2026-11-02", 20, 24), ("krakow", "2026-11-03", 30, 24),
                   ("warsaw", "2026-11-02", 5, 24)])
    conn = dd.open_readonly(db)
    both = dd.daily_means(conn, ["krakow", "warsaw"], "pm2_5", datetime.date(2026, 11, 2), datetime.date(2026, 11, 3))
    assert list(zip(both["city"], both["value"])) == [("krakow", 20.0), ("warsaw", 5.0), ("krakow", 30.0)]
    only = dd.daily_means(conn, ["warsaw"], "pm2_5", datetime.date(2026, 11, 1), datetime.date(2026, 11, 30))
    assert list(only["city"]) == ["warsaw"]


def test_daily_means_skip_incomplete_days(tmp_path):
    db = tmp_path / "t.db"
    fill_days(db, [("krakow", "2026-11-01", 10, 24), ("krakow", "2026-11-02", 99, 23)])
    df = dd.daily_means(dd.open_readonly(db), ["krakow"], "pm2_5", datetime.date(2026, 11, 1), datetime.date(2026, 11, 2))
    assert list(df["value"]) == [10.0]


def test_daily_means_without_cities_is_empty(tmp_path):
    db = tmp_path / "t.db"
    fill_days(db, [("krakow", "2026-11-01", 10, 24)])
    df = dd.daily_means(dd.open_readonly(db), [], "pm2_5", datetime.date(2026, 11, 1), datetime.date(2026, 11, 1))
    assert df.empty


def test_hour_month_table_averages_each_hour_of_each_month(tmp_path):
    db = tmp_path / "t.db"
    make_db(db, [
        ("krakow", "2026-10-01 05:00:00", "pm2_5", 10), ("krakow", "2026-10-02 05:00:00", "pm2_5", 20),
        ("krakow", "2026-11-01 05:00:00", "pm2_5", 40), ("krakow", "2026-11-01 23:00:00", "pm2_5", 60),
        ("warsaw", "2026-10-01 05:00:00", "pm2_5", 999),
    ])
    table, days = dd.hour_month_table(dd.open_readonly(db), "krakow", "pm2_5")
    assert list(table.index) == list(range(24)) and list(table.columns) == ["2026-10", "2026-11"]
    assert table.loc[5, "2026-10"] == 15.0 and table.loc[5, "2026-11"] == 40.0
    assert table.loc[23, "2026-11"] == 60.0 and pd.isna(table.loc[23, "2026-10"])
    assert list(days) == [2, 1]


def test_hour_month_table_of_a_city_without_data_is_empty(tmp_path):
    db = tmp_path / "t.db"
    make_db(db, [("krakow", "2026-10-01 05:00:00", "pm2_5", 10)])
    table, days = dd.hour_month_table(dd.open_readonly(db), "gdansk", "pm2_5")
    assert table.empty and days.empty
