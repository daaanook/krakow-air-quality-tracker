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
