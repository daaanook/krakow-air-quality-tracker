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
