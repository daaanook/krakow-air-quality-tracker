"""Day 17: heating season vs the rest of the period, with a permutation test.

Run from the project folder (with the virtual environment on):
    python3 src/heating.py

ASSUMPTION: the heating season is taken as 15 October - 14 April (a common rule of thumb in Poland;
the real start depends on the weather and on each building). Change HEATING_START / HEATING_END to test other dates.

Saves reports/heating_season.md and images/heating_vs_rest.png.
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from hourly import read_pollutant  # noqa: E402
from load import DB_PATH  # noqa: E402
from patterns import daily_means  # noqa: E402

HEATING_START = (10, 15)   # (month, day): heating season begins
HEATING_END = (4, 15)      # first day AFTER the heating season
REPORT_PATH = Path("reports/heating_season.md")
IMAGE_PATH = Path("images/heating_vs_rest.png")


def is_heating(date):
    """True if the date is inside the heating season (15 Oct - 14 Apr)."""
    md = (date.month, date.day)
    return md >= HEATING_START or md < HEATING_END


def split_groups(daily):
    """Daily PM2.5 values split into (heating days, other days) as numpy arrays."""
    mask = np.array([is_heating(d) for d in daily.index])
    values = daily["value"].to_numpy(dtype=float)
    return values[mask], values[~mask]


def permutation_test(a, b, n_permutations=10_000, seed=42):
    """Two-sided permutation test for the difference of means (a - b).

    Idea: if the group label did not matter, shuffling the labels would give differences as large as the
    real one quite often. The p-value is the share of shuffles with a difference at least as extreme.
    Returns (observed difference, p-value).
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    observed = a.mean() - b.mean()
    pooled = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(n_permutations):
        rng.shuffle(pooled)
        diff = pooled[: len(a)].mean() - pooled[len(a):].mean()
        if abs(diff) >= abs(observed):
            count += 1
    return observed, (count + 1) / (n_permutations + 1)  # +1: the real labelling is one of the possible ones


def summarize(values):
    return {"days": len(values), "mean": float(np.mean(values)), "median": float(np.median(values))}


def plot_groups(heating, other, path=IMAGE_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.boxplot([other, heating], tick_labels=[f"Other days\n({len(other)} days)", f"Heating season\n({len(heating)} days)"],
               widths=0.5, patch_artist=True, boxprops={"facecolor": "#cfe3f1"}, medianprops={"color": "#1d4e6e"})
    ax.set_ylabel("PM2.5 daily mean, μg/m³")
    ax.set_title("Krakow: PM2.5 in the heating season vs other days", loc="left")
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Source: CAMS model via Open-Meteo (model output). Heating season assumed 15 Oct - 14 Apr.",
             fontsize=8, color="#666666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def to_markdown(heating, other, observed, p_value, first, last, n_permutations):
    h, o = summarize(heating), summarize(other)
    return "\n".join([
        "# Heating season vs other days (PM2.5)", "",
        f"Complete days from {first:%Y-%m-%d} to {last:%Y-%m-%d}. Heating season assumed: 15 October - 14 April.", "",
        "| Group | Days | Mean, μg/m³ | Median, μg/m³ |", "|---|---|---|---|",
        f"| Other days | {o['days']} | {o['mean']:.1f} | {o['median']:.1f} |",
        f"| Heating season | {h['days']} | {h['mean']:.1f} | {h['median']:.1f} |", "",
        f"Difference of means (heating - other): {observed:+.1f} μg/m³.",
        f"Permutation test ({n_permutations:,} shuffles, two-sided): p = {p_value:.4f}.", "",
        "## How to read this", "",
        "- The p-value is the share of random relabellings of the days that give a difference at least as large as the real one.",
        "- Neighbouring days are not independent (smog episodes last several days), so the real uncertainty is larger than the p-value suggests.",
        "- The groups also differ in temperature, wind and day length, so this does not prove that heating alone is the cause.",
        "- The heating season dates are an assumption; the data covers only the first weeks of the season.", ""])


def main():
    conn = sqlite3.connect(DB_PATH)
    daily = daily_means(read_pollutant(conn, "pm2_5"))
    conn.close()
    heating, other = split_groups(daily)
    if len(heating) < 5 or len(other) < 5:
        print(f"Too few days in a group (heating {len(heating)}, other {len(other)}). Run  python3 src/update.py  first.")
        return
    n = 10_000
    observed, p_value = permutation_test(heating, other, n_permutations=n)
    report = to_markdown(heating, other, observed, p_value, daily.index.min(), daily.index.max(), n)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")
    plot_groups(heating, other)
    print(report)
    print(f"Saved to {REPORT_PATH} and {IMAGE_PATH}")


if __name__ == "__main__":
    main()
