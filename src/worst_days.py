"""Day 16: the ten worst days (highest daily mean PM2.5) and the weather on those days.

Run from the project folder (with the virtual environment on):
    python3 src/worst_days.py

Saves reports/worst_days.md.
"""
import sqlite3
from pathlib import Path

from load import DB_PATH
from views import create_views

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "worst_days.sql"
REPORT_PATH = Path("reports/worst_days.md")
MARKER = "-- name: all_days_average"


def load_queries():
    """The SQL file holds two queries: the ten worst days and the all-days average."""
    text = SQL_FILE.read_text(encoding="utf-8")
    worst, average = text.split(MARKER)
    return worst, average


def fetch(conn):
    create_views(conn)
    worst_sql, average_sql = load_queries()
    worst = conn.execute(worst_sql).fetchall()
    average = conn.execute(average_sql).fetchone()
    return worst, average


def fmt(value):
    return "-" if value is None else f"{value:g}"


def to_markdown(worst, average):
    pm25, temperature, wind, humidity, days = average
    lines = ["# The ten worst days for PM2.5", "",
             "| Day | PM2.5, μg/m³ | Temperature, °C | Wind, km/h | Humidity, % |",
             "|---|---|---|---|---|"]
    for day, pm, t, w, h in worst:
        lines.append(f"| {day} | {fmt(pm)} | {fmt(t)} | {fmt(w)} | {fmt(h)} |")
    lines += ["", f"For comparison, the average of all {days} complete days that have both air quality and weather: "
              f"PM2.5 {fmt(pm25)} μg/m³, temperature {fmt(temperature)} °C, wind {fmt(wind)} km/h, humidity {fmt(humidity)} %.",
              "", "A dash means that there is no complete weather data for that day (the weather history is shorter).", ""]
    return "\n".join(lines)


def main():
    conn = sqlite3.connect(DB_PATH)
    worst, average = fetch(conn)
    conn.close()
    if not worst:
        print("No complete days. Run  python3 src/update.py  first.")
        return
    report = to_markdown(worst, average)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {REPORT_PATH}")


if __name__ == "__main__":
    main()
