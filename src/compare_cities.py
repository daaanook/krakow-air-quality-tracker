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
    wide = wide.reindex(columns=[city_a, city_b])   # a city without any data becomes an empty column
    return wide.dropna()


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


def to_markdown(stats, month_table, pollutant_name="PM2.5"):
    """Short report text. Differences are written as numbers; the reading of them is left to the README."""
    lines = [
        f"# Krakow and Warsaw: daily mean {pollutant_name}",
        "",
        f"Days complete in both cities: {stats['days']} ({stats['first_day']} to {stats['last_day']}).",
        "",
        "| | Krakow | Warsaw |",
        "|---|---|---|",
        f"| Mean of daily means, μg/m³ | {stats['mean_a']} | {stats['mean_b']} |",
        f"| Days above the WHO guideline (15 μg/m³) | {stats['above_a']} | {stats['above_b']} |",
        "",
        f"- Warsaw minus Krakow, mean difference per day: {stats['mean_diff']} μg/m³",
        f"- Days when Warsaw was higher than Krakow: {stats['share_b_higher']} %",
        f"- Correlation of the two daily series: {stats['correlation']}",
        "",
        "| Month | Krakow | Warsaw | Days |",
        "|---|---|---|---|",
    ]
    for month, row in month_table.iterrows():
        lines.append(f"| {month} | {row['krakow']} | {row['warsaw']} | {int(row['days'])} |")
    lines += [
        "",
        "Limits of this comparison: the values are model output for one point in each city centre, not station",
        "measurements; the first and last months are partial; neighbouring days are not independent, so a",
        "difference of a few μg/m³ over about three months should not be over-interpreted.",
        "",
    ]
    return "\n".join(lines)


def main():
    conn = sqlite3.connect(DB_PATH)
    try:
        daily = fetch_daily(conn)
    finally:
        conn.close()
    paired = pair_days(daily, "pm2_5")
    if paired.empty:
        print("No days with data for both cities. Run: python3 src/cities.py --past-days 92")
        return
    stats = compare(paired)
    table = monthly(paired)
    plot_comparison(paired, IMAGE_PATH)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(to_markdown(stats, table), encoding="utf-8")
    print(to_markdown(stats, table))
    print(f"Chart: {IMAGE_PATH}   Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
