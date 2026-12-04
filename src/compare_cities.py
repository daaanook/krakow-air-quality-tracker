"""Day 20: compare Krakow and Warsaw (daily mean PM2.5 and PM10).

Needs the table city_air_quality (python3 src/cities.py --past-days 92).

Run from the project folder (with the virtual environment on):
    python3 src/compare_cities.py
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from load import DB_PATH  # noqa: E402

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "city_daily.sql"
IMAGE_PATH = Path("images/city_comparison.png")
REPORT_PATH = Path("reports/city_comparison.md")
WHO_PM25_DAILY = 15  # μg/m³, WHO guideline 2021 (24 h mean)


def fetch_daily(conn):
    """Daily means of all cities as a table with columns city, pollutant, day, avg_value."""
    rows = conn.execute(SQL_FILE.read_text(encoding="utf-8")).fetchall()
    df = pd.DataFrame(rows, columns=["city", "pollutant", "day", "avg_value"])
    df["day"] = pd.to_datetime(df["day"])
    return df


def pair_days(daily, pollutant, city_a="krakow", city_b="warsaw"):
    """One row per day that is complete in BOTH cities. Columns: the two cities."""
    part = daily[daily["pollutant"] == pollutant]
    wide = part.pivot(index="day", columns="city", values="avg_value")
    return wide[[city_a, city_b]].dropna()


def compare(paired, city_a="krakow", city_b="warsaw", threshold=WHO_PM25_DAILY):
    """Numbers for the comparison of two cities on the same days."""
    diff = paired[city_b] - paired[city_a]
    return {
        "days": len(paired),
        "first_day": paired.index.min().date().isoformat(),
        "last_day": paired.index.max().date().isoformat(),
        "mean_a": round(paired[city_a].mean(), 1),
        "mean_b": round(paired[city_b].mean(), 1),
        "mean_diff": round(diff.mean(), 1),          # city_b minus city_a
        "share_b_higher": round((diff > 0).mean() * 100),
        "correlation": round(paired[city_a].corr(paired[city_b]), 2),
        "above_a": int((paired[city_a] > threshold).sum()),
        "above_b": int((paired[city_b] > threshold).sum()),
    }


def monthly(paired, city_a="krakow", city_b="warsaw"):
    """Mean per calendar month and the number of days behind it."""
    grouped = paired.groupby(paired.index.to_period("M"))
    out = grouped[[city_a, city_b]].mean().round(1)
    out["days"] = grouped.size()
    return out


def plot_comparison(paired, path=IMAGE_PATH, city_a="krakow", city_b="warsaw"):
    """7-day rolling mean of daily PM2.5 for both cities, with the WHO guideline."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rolling = paired.rolling(7, min_periods=7).mean()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(rolling.index, rolling[city_a], label="Krakow", color="#1f6f8b", linewidth=2)
    ax.plot(rolling.index, rolling[city_b], label="Warsaw", color="#d1603d", linewidth=2)
    ax.axhline(WHO_PM25_DAILY, color="gray", linestyle="--", linewidth=1)
    ax.text(rolling.index[0], WHO_PM25_DAILY + 0.4, "WHO guideline, 24 h (15)", color="gray", fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    ax.set_ylabel("PM2.5, μg/m³ (7-day mean of daily means)")
    ax.set_title("PM2.5 in Krakow and Warsaw (model data)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Data: Open-Meteo Air Quality API (CAMS model, city centre). Only days complete in both cities.",
             fontsize=7, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
