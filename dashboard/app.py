"""Day 22: skeleton of the Streamlit dashboard. It only reads from the SQLite database.

Run from the project folder (with the virtual environment on):
    streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import streamlit as st  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dashboard_data import (  # noqa: E402
    DB_FILE, POLLUTANTS, WHO_24H, coverage, key_numbers, last_hours, list_cities, open_readonly,
)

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
pollutant = st.sidebar.radio("Pollutant", list(POLLUTANTS), format_func=POLLUTANTS.get)
st.sidebar.markdown("Filters by date come in the next steps.")

hours = last_hours(conn, city, pollutant)
numbers = key_numbers(hours, pollutant)
name = POLLUTANTS[pollutant]

st.subheader(f"{name} in {city.capitalize()}: the last 24 hours in the database")
if numbers is None:
    st.info(f"No {name} values for {city.capitalize()} yet.")
else:
    st.caption(f"The newest hour in the database is {numbers['latest_time']:%Y-%m-%d %H:%M}. "
               "To refresh the data run: python3 src/cities.py --past-days 7")
    if numbers["hours"] < 24:
        st.warning(f"Only {numbers['hours']} hours are available.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Latest hour, μg/m³", numbers["latest"])
    col2.metric("Mean of the period, μg/m³", numbers["mean"],
                help=f"{numbers['mean_vs_guideline']} x the WHO 24-hour guideline ({numbers['guideline']} μg/m³)")
    col3.metric("Highest hour, μg/m³", numbers["peak"], help=f"at {numbers['peak_time']:%Y-%m-%d %H:%M}")

    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(hours["time"], hours["value"], color="#1f6f8b", linewidth=2)
    ax.axhline(WHO_24H[pollutant], color="gray", linestyle="--", linewidth=1, label="WHO 24-hour guideline")
    ax.set_ylabel(f"{name}, μg/m³")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

st.subheader(f"What the database holds for {city.capitalize()}")
table = coverage(conn)
st.dataframe(table[table["city"] == city].drop(columns="city"), hide_index=True)

st.caption("Data: Open-Meteo.com (CC BY 4.0), CAMS European air quality forecasts.")
conn.close()
