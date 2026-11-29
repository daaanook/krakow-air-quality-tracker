"""Day 15: create the SQL views (daily average and 7-day rolling average) and show the latest rows.

Run from the project folder (with the virtual environment on):
    python3 src/views.py
"""
import sqlite3
from pathlib import Path

from load import DB_PATH

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "views.sql"


def create_views(conn):
    """Create the views from sql/views.sql. Safe to run many times (CREATE VIEW IF NOT EXISTS)."""
    conn.executescript(SQL_FILE.read_text(encoding="utf-8"))


def latest_rows(conn, pollutant="pm2_5", limit=10):
    return conn.execute(
        "SELECT day, avg_value, rolling_7d_avg, days_in_window FROM daily_air_rolling "
        "WHERE pollutant = ? ORDER BY day DESC LIMIT ?",
        (pollutant, limit),
    ).fetchall()


def main():
    conn = sqlite3.connect(DB_PATH)
    create_views(conn)
    print("Latest days for pm2_5 (day, daily mean, 7-day rolling mean, days in window):")
    for row in latest_rows(conn):
        print("  ", row)
    conn.close()


if __name__ == "__main__":
    main()
