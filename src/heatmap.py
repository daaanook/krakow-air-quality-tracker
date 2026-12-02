"""Day 18: heatmap of average PM2.5 by hour of the day and month.

Run from the project folder (with the virtual environment on):
    python3 src/heatmap.py
"""
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "hour_month.sql"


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
