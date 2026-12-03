"""Tests for src/cities.py. Run from the project folder:  python3 -m pytest"""
import sys
from pathlib import Path
from unittest import mock

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cities  # noqa: E402
import load  # noqa: E402

PAYLOAD = {
    "hourly_units": {"time": "iso8601", "pm10": "μg/m³", "pm2_5": "μg/m³"},
    "hourly": {"time": ["2026-11-14T00:00", "2026-11-14T01:00"], "pm10": [30.0, 28.0], "pm2_5": [22.0, None]},
}


def test_params_use_the_coordinates_of_the_city():
    krakow = cities.build_params("krakow", 5)
    warsaw = cities.build_params("warsaw", 5)
    assert krakow["latitude"] == 50.0647 and warsaw["latitude"] == 52.2297
    assert warsaw["past_days"] == 5 and warsaw["hourly"] == "pm10,pm2_5"


def test_unknown_city_is_an_error():
    with pytest.raises(KeyError):
        cities.build_params("gdansk", 3)


def test_fetch_city_sends_the_request_for_that_city():
    fake = mock.Mock(status_code=200)
    fake.json.return_value = PAYLOAD
    with mock.patch.object(requests, "get", return_value=fake) as get:
        assert cities.fetch_city("warsaw", past_days=2) == PAYLOAD
    assert get.call_args.kwargs["params"]["latitude"] == 52.2297


def test_load_city_skips_missing_values_and_counts_new_rows():
    conn = load.connect(":memory:")
    assert cities.load_city(conn, "warsaw", PAYLOAD) == 3        # 4 values, one is missing


def test_loading_twice_creates_no_duplicates():
    conn = load.connect(":memory:")
    cities.load_city(conn, "warsaw", PAYLOAD)
    assert cities.load_city(conn, "warsaw", PAYLOAD) == 0


def test_the_same_hour_can_exist_for_two_cities():
    conn = load.connect(":memory:")
    cities.load_city(conn, "krakow", PAYLOAD)
    assert cities.load_city(conn, "warsaw", PAYLOAD) == 3
    count = conn.execute("SELECT COUNT(DISTINCT city) FROM city_air_quality").fetchone()[0]
    assert count == 2


def test_empty_payload_loads_nothing():
    conn = load.connect(":memory:")
    assert cities.load_city(conn, "warsaw", {}) == 0


def test_main_loads_every_city_and_is_repeatable(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cities, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(cities, "fetch_city", lambda city, past_days: PAYLOAD)
    cities.main(["--past-days", "2"])
    cities.main(["--past-days", "2"])
    out = capsys.readouterr().out
    assert "krakow" in out and "warsaw" in out
    conn = cities.connect(tmp_path / "test.db")
    assert conn.execute("SELECT COUNT(*) FROM city_air_quality").fetchone()[0] == 6   # 3 rows x 2 cities, no duplicates
