"""Weekend vs weekdays: is PM2.5 different on Saturdays and Sundays?

Two checks, both with a permutation test (the same one as in heating.py):
  1. raw daily means, weekend days against weekdays;
  2. each day divided by the mean of the 7 days around it (centered), so that the strong rise from
     summer to late autumn does not hide or fake a weekday pattern.

Run from the project folder (with the virtual environment on):
    python3 src/weekend.py
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from heating import permutation_test
from hourly import read_pollutant
from load import DB_PATH
from patterns import daily_means

REPORT_PATH = Path("reports/weekend.md")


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


def to_markdown(result, first, last, n_permutations):
    """Report text. The reading of the numbers is in the README."""
    raw, rel = result["raw"], result["relative"]
    return "\n".join([
        "# Weekend vs weekdays (PM2.5)",
        "",
        f"Complete days from {first} to {last}. Permutation test with {n_permutations:,} shuffles, two-sided.",
        "",
        "| Check | Weekend days | Weekdays | Weekend mean | Weekday mean | Difference | p-value |",
        "|---|---|---|---|---|---|---|",
        f"| Daily mean PM2.5, μg/m³ | {raw['weekend_days']} | {raw['weekdays']} | {raw['weekend_mean']:.1f} | "
        f"{raw['weekday_mean']:.1f} | {raw['difference']:+.1f} | {raw['p_value']:.3f} |",
        f"| Relative to the 7 days around it (1.00 = same as the week) | {rel['weekend_days']} | {rel['weekdays']} | "
        f"{rel['weekend_mean']:.2f} | {rel['weekday_mean']:.2f} | {rel['difference']:+.2f} | {rel['p_value']:.3f} |",
        "",
        "How to read this:",
        "",
        "- A p-value is the share of random relabellings of the days that give a difference at least as large as the real one. "
        "A large p-value means that the data are compatible with no weekend effect.",
        "- Neighbouring days are not independent, so the real uncertainty is larger than the p-value suggests.",
        "- Model data (CAMS) for one point in Krakow, about three months in autumn; Polish holidays are not treated separately.",
        "",
    ])


def main(n_permutations=10_000):
    conn = sqlite3.connect(DB_PATH)
    try:
        daily = daily_means(read_pollutant(conn, "pm2_5"))
    finally:
        conn.close()
    if len(daily) < 28:
        print(f"Only {len(daily)} complete days. Run: python3 src/update.py")
        return
    result = compare(daily, n_permutations)
    text = to_markdown(result, daily.index.min().date().isoformat(), daily.index.max().date().isoformat(), n_permutations)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(text, encoding="utf-8")
    print(text)
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
