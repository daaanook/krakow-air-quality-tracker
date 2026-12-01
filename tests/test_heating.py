"""Tests for src/heating.py. Run from the project folder:  python3 -m pytest"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import heating  # noqa: E402


def test_is_heating_boundaries():
    assert not heating.is_heating(date(2026, 10, 14))
    assert heating.is_heating(date(2026, 10, 15))
    assert heating.is_heating(date(2027, 1, 20))
    assert heating.is_heating(date(2027, 4, 14))
    assert not heating.is_heating(date(2027, 4, 15))
    assert not heating.is_heating(date(2026, 8, 21))


def test_split_groups_by_date():
    idx = pd.to_datetime(["2026-10-10", "2026-10-14", "2026-10-15", "2026-11-01"])
    daily = pd.DataFrame({"value": [1.0, 2.0, 3.0, 4.0]}, index=idx)
    hot, other = heating.split_groups(daily)
    assert list(hot) == [3.0, 4.0] and list(other) == [1.0, 2.0]


def test_permutation_test_finds_a_clear_difference():
    rng = np.random.default_rng(0)
    a, b = rng.normal(40, 5, 40), rng.normal(20, 5, 40)
    observed, p = heating.permutation_test(a, b, n_permutations=2000)
    assert observed > 15 and p < 0.01


def test_permutation_test_finds_nothing_when_groups_are_the_same():
    rng = np.random.default_rng(1)
    a, b = rng.normal(30, 5, 40), rng.normal(30, 5, 40)
    _, p = heating.permutation_test(a, b, n_permutations=2000)
    assert p > 0.05


def test_permutation_test_is_reproducible_with_the_same_seed():
    a, b = [10, 12, 14, 30], [9, 11, 13, 15]
    assert heating.permutation_test(a, b, 500, seed=3) == heating.permutation_test(a, b, 500, seed=3)


def test_p_value_is_never_zero():
    _, p = heating.permutation_test([100, 101, 102], [1, 2, 3], n_permutations=100)
    assert p > 0


def test_plot_writes_image(tmp_path):
    path = heating.plot_groups(np.array([30.0, 40.0, 35.0]), np.array([10.0, 12.0, 15.0]), tmp_path / "x.png")
    assert path.exists() and path.stat().st_size > 1000
