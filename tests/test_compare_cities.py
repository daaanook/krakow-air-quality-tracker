"""Tests for src/compare_cities.py. Run from the project folder:  python3 -m pytest"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import compare_cities as cc  # noqa: E402
import load  # noqa: E402


def make_db(rows):
    """In-memory database. rows = (city, day, value, number_of_hours_written)."""
    conn = load.connect(":memory:")
    conn.execute(cc_schema())
    for city, day, value, hours in rows:
        for h in range(hours):
            conn.execute(
                "INSERT INTO city_air_quality VALUES (?, ?, 'pm2_5', ?, 'x', 'now')",
                (city, f"{day} {h:02d}:00:00", value),
            )
    conn.commit()
    return conn


def cc_schema():
    import cities
    return cities.SCHEMA



def test_only_complete_days_are_used():
    conn = make_db([("krakow", "2026-11-01", 20.0, 24), ("krakow", "2026-11-02", 99.0, 23)])
    daily = cc.fetch_daily(conn)
    assert list(daily["day"].dt.strftime("%Y-%m-%d")) == ["2026-11-01"]
    assert daily["avg_value"].iloc[0] == 20.0


def test_pair_days_keeps_days_complete_in_both_cities():
    conn = make_db([
        ("krakow", "2026-11-01", 30.0, 24), ("warsaw", "2026-11-01", 20.0, 24),
        ("krakow", "2026-11-02", 40.0, 24), ("warsaw", "2026-11-02", 25.0, 10),   # Warsaw incomplete
    ])
    paired = cc.pair_days(cc.fetch_daily(conn), "pm2_5")
    assert len(paired) == 1
    assert paired.iloc[0]["krakow"] == 30.0 and paired.iloc[0]["warsaw"] == 20.0


def paired_example():
    index = pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-03", "2026-12-01"])
    return pd.DataFrame({"krakow": [30.0, 10.0, 40.0, 50.0], "warsaw": [20.0, 12.0, 30.0, 45.0]}, index=index)


def test_compare_numbers():
    stats = cc.compare(paired_example())
    assert stats["days"] == 4
    assert stats["mean_a"] == 32.5 and stats["mean_b"] == 26.8
    assert stats["mean_diff"] == -5.8            # Warsaw minus Krakow
    assert stats["share_b_higher"] == 25         # only 2026-11-02
    assert stats["above_a"] == 3 and stats["above_b"] == 3   # 10 is below 15; 12 is below 15


def test_monthly_means_and_day_counts():
    table = cc.monthly(paired_example())
    assert list(table["days"]) == [3, 1]
    assert table.iloc[0]["krakow"] == 26.7
    assert table.iloc[1]["warsaw"] == 45.0


def test_markdown_contains_the_numbers_and_the_limits():
    paired = paired_example()
    text = cc.to_markdown(cc.compare(paired), cc.monthly(paired))
    assert "-5.8" in text and "| 2026-12 |" in text
    assert "not station" in text


def test_main_writes_report_and_chart(tmp_path, monkeypatch):
    import cities
    db = tmp_path / "t.db"
    conn = cities.connect(db)
    conn.execute(cities.SCHEMA)
    for city, value in (("krakow", 30.0), ("warsaw", 20.0)):
        for day in range(1, 11):
            for h in range(24):
                conn.execute(
                    "INSERT INTO city_air_quality VALUES (?, ?, 'pm2_5', ?, 'x', 'now')",
                    (city, f"2026-11-{day:02d} {h:02d}:00:00", value),
                )
    conn.commit()
    conn.close()
    monkeypatch.setattr(cc, "DB_PATH", db)
    monkeypatch.setattr(cc, "IMAGE_PATH", tmp_path / "chart.png")
    monkeypatch.setattr(cc, "REPORT_PATH", tmp_path / "report.md")
    cc.main()
    assert (tmp_path / "chart.png").stat().st_size > 0
    assert "Days complete in both cities: 10" in (tmp_path / "report.md").read_text(encoding="utf-8")


def test_identical_cities_have_no_difference():
    index = pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-03"])
    paired = pd.DataFrame({"krakow": [10.0, 20.0, 30.0], "warsaw": [10.0, 20.0, 30.0]}, index=index)
    stats = cc.compare(paired)
    assert stats["mean_diff"] == 0 and stats["share_b_higher"] == 0 and stats["correlation"] == 1.0


def test_pair_days_is_empty_when_one_city_has_no_data():
    conn = make_db([("krakow", "2026-11-01", 30.0, 24)])
    paired = cc.pair_days(cc.fetch_daily(conn), "pm2_5")
    assert paired.empty


def test_main_prints_a_hint_when_there_is_nothing_to_compare(tmp_path, monkeypatch, capsys):
    import cities
    db = tmp_path / "t.db"
    conn = cities.connect(db)
    conn.execute(cities.SCHEMA)
    conn.commit()
    conn.close()
    monkeypatch.setattr(cc, "DB_PATH", db)
    cc.main()
    assert "python3 src/cities.py" in capsys.readouterr().out
