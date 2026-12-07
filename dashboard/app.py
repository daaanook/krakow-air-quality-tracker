"""Day 22: skeleton of the Streamlit dashboard. It only reads from the SQLite database.

Run from the project folder (with the virtual environment on):
    streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dashboard_data import DB_FILE, coverage, list_cities, open_readonly  # noqa: E402

st.set_page_config(page_title="Air quality: Krakow and Warsaw", layout="wide")
st.title("Air quality in Krakow and Warsaw")
st.caption("Hourly PM10 and PM2.5, model data from the Open-Meteo Air Quality API (CAMS). Not station measurements.")

try:
    conn = open_readonly(DB_FILE)
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()

cities = list_cities(conn)
if not cities:
    st.warning("The table city_air_quality is empty. Run: python3 src/cities.py --past-days 92")
    st.stop()

city = st.sidebar.selectbox("City", cities, format_func=str.capitalize)
st.sidebar.markdown("Charts and filters come in the next steps.")

st.subheader(f"What the database holds for {city.capitalize()}")
table = coverage(conn)
st.dataframe(table[table["city"] == city].drop(columns="city"), hide_index=True)

st.caption("Data: Open-Meteo.com (CC BY 4.0), CAMS European air quality forecasts.")
conn.close()
