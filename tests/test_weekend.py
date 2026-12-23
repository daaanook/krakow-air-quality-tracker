"""Tests for src/weekend.py. Run from the project folder:  python3 -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import weekend  # noqa: E402


def make_daily(values, start="2026-11-02"):    # 2026-11-02 is a Monday
    index = pd.date_range(start, periods=len(values), freq="D", name="date")
    return pd.DataFrame({"value": values}, index=index)


def test_saturday_and_sunday_are_the_weekend():
    assert weekend.is_weekend(pd.Timestamp("2026-11-07"))       # Saturday
    assert weekend.is_weekend(pd.Timestamp("2026-11-08"))       # Sunday
    assert not weekend.is_weekend(pd.Timestamp("2026-11-06"))   # Friday
    assert not weekend.is_weekend(pd.Timestamp("2026-11-09"))   # Monday


def test_split_weekend():
    daily = make_daily([1, 2, 3, 4, 5, 6, 7, 8])                # Mon..Sun, Mon
    weekend_days, weekdays = weekend.split_weekend(daily)
    assert list(weekend_days) == [6.0, 7.0]
    assert list(weekdays) == [1.0, 2.0, 3.0, 4.0, 5.0, 8.0]


def test_relative_to_week_removes_a_steady_trend():
    daily = make_daily([10.0 + 2 * i for i in range(21)])       # rises by 2 every day
    relative = weekend.relative_to_week(daily)
    assert len(relative) == 21 - 6                              # 3 days lost at each end
    # in a straight line the centered mean equals the middle value, so every ratio is exactly 1
    assert relative["value"].tolist() == pytest.approx([1.0] * 15)


def test_relative_to_week_shows_a_clean_day_inside_a_polluted_week():
    values = [40.0] * 7
    values[3] = 10.0                                            # one clean day in the middle
    relative = weekend.relative_to_week(make_daily(values))
    assert len(relative) == 1
    assert relative["value"].iloc[0] == pytest.approx(10.0 / np.mean(values))


def test_compare_finds_a_clear_weekend_effect():
    values = []
    for week in range(8):
        values += [40.0, 40.0, 40.0, 40.0, 40.0, 20.0, 20.0]  # weekends are half as polluted
    result = weekend.compare(make_daily(values), n_permutations=500)
    assert result["raw"]["difference"] == pytest.approx(-20.0)
    assert result["raw"]["p_value"] < 0.01
    assert result["relative"]["difference"] < 0 and result["relative"]["p_value"] < 0.05


def test_compare_finds_nothing_in_a_flat_series():
    result = weekend.compare(make_daily([25.0] * 28), n_permutations=200)
    assert result["raw"]["difference"] == 0 and result["raw"]["p_value"] == 1.0


def test_markdown_has_both_checks_and_the_reading_guide():
    result = weekend.compare(make_daily([25.0, 30.0] * 14), n_permutations=100)
    text = weekend.to_markdown(result, "2026-11-02", "2026-11-29", 100)
    assert "Daily mean PM2.5" in text and "Relative to the 7 days" in text and "not independent" in text


def test_main_prints_a_hint_when_there_are_too_few_days(tmp_path, monkeypatch, capsys):
    import load
    db = tmp_path / "t.db"
    load.connect(db).close()
    monkeypatch.setattr(weekend, "DB_PATH", db)
    monkeypatch.setattr(weekend, "REPORT_PATH", tmp_path / "report.md")
    weekend.main()
    assert "Only 0 complete days" in capsys.readouterr().out
    assert not (tmp_path / "report.md").exists()
