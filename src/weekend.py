"""Weekend vs weekdays: is PM2.5 different on Saturdays and Sundays?

Two checks, both with a permutation test (the same one as in heating.py):
  1. raw daily means, weekend days against weekdays;
  2. each day divided by the mean of the 7 days around it (centered), so that the strong rise from
     summer to late autumn does not hide or fake a weekday pattern.

Run from the project folder (with the virtual environment on):
    python3 src/weekend.py
"""
import sqlite3

import numpy as np
import pandas as pd

from heating import permutation_test
from hourly import read_pollutant
from load import DB_PATH
from patterns import daily_means


def is_weekend(date):
    """True for Saturday and Sunday."""
    return date.day_of_week >= 5


def split_weekend(daily, column="value"):
    """Values of the column split into (weekend days, weekdays) as numpy arrays."""
    mask = np.array([is_weekend(d) for d in daily.index])
    values = daily[column].to_numpy(dtype=float)
    return values[mask], values[~mask]


def relative_to_week(daily):
    """Each day's value divided by the mean of the 7 days around it (3 before, the day itself, 3 after).

    1.0 means "as polluted as the week around it". The first and last 3 days have no full window and are dropped.
    """
    around = daily["value"].rolling(7, center=True, min_periods=7).mean()
    out = pd.DataFrame({"value": daily["value"] / around}).dropna()
    out.index.name = daily.index.name
    return out


def compare(daily, n_permutations=10_000):
    """Numbers for both checks: raw values and values relative to the week."""
    result = {}
    for name, table in (("raw", daily), ("relative", relative_to_week(daily))):
        weekend_days, weekdays = split_weekend(table)
        observed, p_value = permutation_test(weekend_days, weekdays, n_permutations=n_permutations)
        result[name] = {
            "weekend_days": len(weekend_days),
            "weekdays": len(weekdays),
            "weekend_mean": float(weekend_days.mean()),
            "weekday_mean": float(weekdays.mean()),
            "difference": float(observed),
            "p_value": float(p_value),
        }
    return result
