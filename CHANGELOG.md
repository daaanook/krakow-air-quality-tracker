# Changelog

## Unreleased

- Tests can no longer use the network: `tests/conftest.py` blocks connections, so the whole suite runs offline and does not need the database.
- Dashboard: new hour-of-day by month heatmap for the selected city and pollutant (`hour_month_table` in `src/dashboard_data.py`), with tests.
- Results of the worst days, the heating season and the hour-month heatmap are now written up in the README, with reports and charts.
- Plan: all 30 days are marked as done.
- New analysis: weekend vs weekdays (`src/weekend.py`, `reports/weekend.md`); no weekend effect found in these data.

## v1.0 (December 2026)

First complete version of the 30-day project.

**Data**
- Hourly PM10 and PM2.5 (Open-Meteo Air Quality API, CAMS model) and weather for Krakow; PM10 and PM2.5 for Warsaw.
- SQLite database with three tables (`air_quality`, `weather`, `city_air_quality`); repeated loads never create duplicates.
- Incremental update, retries with waiting, data quality report.
- `src/collect.py` and a macOS launchd job for the daily collection.

**Analysis** (model data, about three months in autumn)
- PM2.5 by hour, weekday and month; days above the WHO and EU thresholds; PM2.5 and wind.
- Krakow compared with Warsaw on the same days.
- Baseline forecast "tomorrow equals today" and a linear model with weather, compared with a split by time and a walk-forward test with a bootstrap range. Result: the model does not clearly beat the baseline.

**Dashboard**
- Streamlit page (read-only access to the database): last 24 hours, key numbers, daily means with city and date filters.

**Known limits:** see the Limitations section of the README. Scripts for the worst days, the heating season and the hour-month heatmap are included, but their results are not written up yet.
