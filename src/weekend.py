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
