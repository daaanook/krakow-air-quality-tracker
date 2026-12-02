"""Day 18: heatmap of average PM2.5 by hour of the day and month.

Run from the project folder (with the virtual environment on):
    python3 src/heatmap.py
"""
import sqlite3
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from load import DB_PATH  # noqa: E402

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "hour_month.sql"
IMAGE_PATH = Path("images/heatmap_hour_month.png")
REPORT_PATH = Path("reports/hour_month.md")


def fetch_hour_month(conn, now=None):
    """Average PM2.5 for each (month, hour) as a table with columns month, hour, avg_value, days."""
    now = now or datetime.now()
    sql = SQL_FILE.read_text(encoding="utf-8")
    rows = conn.execute(sql, {"now": now.strftime("%Y-%m-%d %H:%M:%S")}).fetchall()
    return pd.DataFrame(rows, columns=["month", "hour", "avg_value", "days"])


def to_pivot(df):
    """Rows = hour of the day (0-23, all of them), columns = months, values = average PM2.5."""
    pivot = df.pivot(index="hour", columns="month", values="avg_value")
    return pivot.reindex(range(24))


def plot_heatmap(pivot, days_per_month, path=IMAGE_PATH):
    """Draw the heatmap with the value written in every cell. Month labels show how many days are behind them."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(1.6 * len(pivot.columns) + 3, 8))
    image = ax.imshow(pivot.to_numpy(dtype=float), aspect="auto", cmap="YlOrRd")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels([f"{m}\n({days_per_month.get(m, 0)} days)" for m in pivot.columns])
    ax.set_yticks(range(24))
    ax.set_yticklabels([f"{h:02d}:00" for h in range(24)])
    ax.set_ylabel("Hour of the day (local time)")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            value = pivot.iat[i, j]
            if pd.notna(value):
                dark = value > 0.7 * pivot.max().max()  # white text on the darkest cells
                ax.text(j, i, f"{value:.0f}", ha="center", va="center", fontsize=8,
                        color="white" if dark else "black")
    fig.colorbar(image, ax=ax, label="PM2.5, μg/m³ (mean)")
    ax.set_title("Krakow: PM2.5 by hour of the day and month", loc="left")
    fig.text(0.01, 0.01, "Source: CAMS model via Open-Meteo (model output). August and November are partial months.",
             fontsize=8, color="#666666")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def to_markdown(pivot, days_per_month):
    """The same numbers as a markdown table (for the repository, next to the picture)."""
    header = "| Hour | " + " | ".join(f"{m} ({days_per_month.get(m, 0)} days)" for m in pivot.columns) + " |"
    lines = ["# PM2.5 by hour of the day and month (mean, μg/m³)", "", header,
             "|---|" + "---|" * len(pivot.columns)]
    for hour, row in pivot.iterrows():
        cells = ["-" if pd.isna(v) else f"{v:.1f}" for v in row]
        lines.append(f"| {hour:02d}:00 | " + " | ".join(cells) + " |")
    lines += ["", "August and November are partial months, so compare September and October first.", ""]
    return "\n".join(lines)


def main():
    conn = sqlite3.connect(DB_PATH)
    df = fetch_hour_month(conn)
    conn.close()
    if df.empty:
        print("No PM2.5 data. Run  python3 src/update.py  first.")
        return
    pivot = to_pivot(df)
    days_per_month = df.groupby("month")["days"].max().to_dict()
    report = to_markdown(pivot, days_per_month)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")
    plot_heatmap(pivot, days_per_month)
    print(report)
    print(f"Saved to {REPORT_PATH} and {IMAGE_PATH}")


if __name__ == "__main__":
    main()
