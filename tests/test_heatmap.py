"""Tests for src/heatmap.py. Run from the project folder:  python3 -m pytest"""
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import heatmap  # noqa: E402


def make_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE air_quality (time TEXT, pollutant TEXT, value REAL, unit TEXT, loaded_at TEXT)")
    rows = [
        ("2026-10-01 08:00:00", "pm2_5", 10.0), ("2026-10-02 08:00:00", "pm2_5", 20.0),   # Oct, hour 8: mean 15
        ("2026-11-01 08:00:00", "pm2_5", 40.0),                                           # Nov, hour 8
        ("2026-11-01 21:00:00", "pm2_5", 60.0),                                           # Nov, hour 21
        ("2026-11-01 08:00:00", "pm10", 999.0),                                           # other pollutant
        ("2026-11-30 12:00:00", "pm2_5", 500.0),                                          # in the future
    ]
    conn.executemany("INSERT INTO air_quality VALUES (?, ?, ?, 'x', 't')", rows)
    return conn


def test_fetch_averages_by_month_and_hour_and_ignores_future_and_other_pollutants():
    df = heatmap.fetch_hour_month(make_db(), now=datetime(2026, 11, 5))
    oct8 = df[(df["month"] == "2026-10") & (df["hour"] == 8)].iloc[0]
    assert oct8["avg_value"] == 15.0 and oct8["days"] == 2
    assert len(df) == 3                      # Oct 8:00, Nov 8:00, Nov 21:00


def test_pivot_has_all_24_hours_and_months_as_columns():
    pivot = heatmap.to_pivot(heatmap.fetch_hour_month(make_db(), now=datetime(2026, 11, 5)))
    assert list(pivot.index) == list(range(24))
    assert list(pivot.columns) == ["2026-10", "2026-11"]
    assert pivot.loc[21, "2026-11"] == 60.0
    assert pivot.loc[3].isna().all()         # no data for 03:00: stays empty, not zero


def test_plot_heatmap_writes_image(tmp_path):
    df = heatmap.fetch_hour_month(make_db(), now=datetime(2026, 11, 5))
    path = heatmap.plot_heatmap(heatmap.to_pivot(df), {"2026-10": 2, "2026-11": 1}, tmp_path / "x.png")
    assert path.exists() and path.stat().st_size > 1000


def test_markdown_table_has_a_row_per_hour_and_dashes_for_missing_values():
    df = heatmap.fetch_hour_month(make_db(), now=datetime(2026, 11, 5))
    text = heatmap.to_markdown(heatmap.to_pivot(df), {"2026-10": 2, "2026-11": 1})
    assert "| 03:00 | - | - |" in text
    assert "| 21:00 | - | 60.0 |" in text
    assert text.count("\n| ") == 25           # header + 24 hours
