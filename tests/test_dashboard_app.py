"""Smoke tests of the Streamlit page (it runs without a browser). Run:  python3 -m pytest"""
import sqlite3
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import cities  # noqa: E402
import dashboard_data  # noqa: E402

APP = str(ROOT / "dashboard" / "app.py")


def run_app(monkeypatch, db_file):
    monkeypatch.setattr(dashboard_data, "DB_FILE", db_file)
    app = AppTest.from_file(APP, default_timeout=30)
    return app.run()


def test_page_shows_an_error_when_the_database_is_missing(tmp_path, monkeypatch):
    app = run_app(monkeypatch, tmp_path / "nothing.db")
    assert not app.exception
    assert any("not found" in e.value for e in app.error)


def test_page_shows_the_title_and_the_cities(tmp_path, monkeypatch):
    db = tmp_path / "t.db"
    conn = sqlite3.connect(db)
    conn.execute(cities.SCHEMA)
    conn.execute("INSERT INTO city_air_quality VALUES ('krakow', '2026-11-01 00:00:00', 'pm10', 5, 'x', 'now')")
    conn.execute("INSERT INTO city_air_quality VALUES ('warsaw', '2026-11-01 00:00:00', 'pm10', 6, 'x', 'now')")
    conn.commit()
    conn.close()
    app = run_app(monkeypatch, db)
    assert not app.exception
    assert app.title[0].value == "Air quality in Krakow and Warsaw"
    assert app.sidebar.selectbox[0].options == ["Krakow", "Warsaw"]   # shown with a capital letter


def test_page_shows_key_numbers_and_a_chart(tmp_path, monkeypatch):
    db = tmp_path / "t.db"
    conn = sqlite3.connect(db)
    conn.execute(cities.SCHEMA)
    for h in range(24):
        conn.execute("INSERT INTO city_air_quality VALUES ('krakow', ?, 'pm2_5', ?, 'x', 'now')",
                     (f"2026-11-01 {h:02d}:00:00", 10.0 + h))
    conn.commit()
    conn.close()
    app = run_app(monkeypatch, db)
    assert not app.exception
    metrics = {m.label: m.value for m in app.metric}
    assert metrics["Latest hour, μg/m³"] == "33.0"
    assert metrics["Highest hour, μg/m³"] == "33.0"
    assert metrics["Mean of the period, μg/m³"] == "21.5"
    assert not app.warning


def test_page_warns_when_less_than_24_hours_exist(tmp_path, monkeypatch):
    db = tmp_path / "t.db"
    conn = sqlite3.connect(db)
    conn.execute(cities.SCHEMA)
    for h in range(5):
        conn.execute("INSERT INTO city_air_quality VALUES ('krakow', ?, 'pm2_5', 20, 'x', 'now')",
                     (f"2026-11-01 {h:02d}:00:00",))
    conn.commit()
    conn.close()
    app = run_app(monkeypatch, db)
    assert any("Only 5 hours" in w.value for w in app.warning)


def two_city_db(tmp_path):
    db = tmp_path / "t.db"
    conn = sqlite3.connect(db)
    conn.execute(cities.SCHEMA)
    for city, value in (("krakow", 30.0), ("warsaw", 20.0)):
        for day in range(1, 11):
            for h in range(24):
                conn.execute("INSERT INTO city_air_quality VALUES (?, ?, 'pm2_5', ?, 'x', 'now')",
                             (city, f"2026-11-{day:02d} {h:02d}:00:00", value))
    conn.commit()
    conn.close()
    return db


def test_daily_section_shows_a_summary_for_both_cities(tmp_path, monkeypatch):
    app = run_app(monkeypatch, two_city_db(tmp_path))
    assert not app.exception
    assert app.sidebar.multiselect[0].value == ["krakow", "warsaw"]
    summary = app.dataframe[0].value
    assert list(summary.index) == ["Krakow", "Warsaw"]
    assert list(summary["Complete days"]) == [10, 10]
    assert list(summary["Mean, μg/m³"]) == [30.0, 20.0]


def test_deselecting_all_cities_shows_a_hint(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard_data, "DB_FILE", two_city_db(tmp_path))
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.sidebar.multiselect[0].set_value([]).run()
    assert not app.exception
    assert any("No complete days" in i.value for i in app.info)


def test_page_has_the_hour_month_heatmap_section(tmp_path, monkeypatch):
    app = run_app(monkeypatch, two_city_db(tmp_path))
    assert not app.exception
    assert any("by hour of the day and month" in h.value for h in app.subheader)
    assert not any("No PM2.5 values" in i.value for i in app.info)


def test_heatmap_section_shows_a_hint_for_a_pollutant_without_data(tmp_path, monkeypatch):
    app = run_app(monkeypatch, two_city_db(tmp_path))          # the test database has only pm2_5
    app.sidebar.radio[0].set_value("pm10").run()
    assert not app.exception
    assert any("No PM10 values" in i.value for i in app.info)
