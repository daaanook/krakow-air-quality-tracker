"""Day 19: air quality for several cities (for the comparison with Krakow).

The original table air_quality holds Krakow only. The table city_air_quality holds any city,
Krakow included, so the cities can be compared with one simple SQL query.

Run from the project folder (with the virtual environment on):
    python3 src/cities.py --past-days 92
"""
import logging

from extract import POLLUTANTS, URL
from http_utils import get_json

log = logging.getLogger(__name__)

CITIES = {
    "krakow": {"latitude": 50.0647, "longitude": 19.9450},
    "warsaw": {"latitude": 52.2297, "longitude": 21.0122},
}


def build_params(city, past_days):
    """Query parameters for one city (both cities are in the same time zone)."""
    return {
        **CITIES[city],
        "hourly": ",".join(POLLUTANTS),
        "past_days": past_days,
        "forecast_days": 1,
        "timezone": "Europe/Warsaw",
    }


def fetch_city(city, past_days=7, timeout=30):
    """Download the air quality data of one city and return it as a Python dictionary."""
    return get_json(URL, build_params(city, past_days), timeout=timeout)
