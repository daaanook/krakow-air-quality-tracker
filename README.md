# Krakow Air Quality Tracker

A Python project that collects hourly air quality and weather data for Krakow and Warsaw, stores it in a SQLite database, analyses patterns (time of day, season, wind, city), tests a simple forecast against a baseline, and shows the results in a Streamlit dashboard. A scheduled job keeps the data up to date.

**Tools:** Python (requests, pandas, numpy, matplotlib, Streamlit), SQL (SQLite), pytest, launchd (macOS scheduling)

**Version:** v1.0, December 2026 (see [CHANGELOG.md](CHANGELOG.md)).

![Dashboard](images/dashboard.png)

*The dashboard on the data until 3 December 2026 (model data, not station measurements).*

## Main results

- **Time of day:** PM2.5 is lowest around 13:00 (11.2 μg/m³) and highest at 21:00 (36.2 μg/m³), more than three times higher.
- **Season:** the monthly mean of PM2.5 rose from 13.3 (September) to 36.1 μg/m³ (November).
- **Thresholds:** 57 of 93 days were above the WHO 24-hour guideline for PM2.5 (15 μg/m³).
- **Heating season (assumed from 15 October):** mean PM2.5 33.0 μg/m³ against 15.7 before. This mixes heating with the season, so it is not proof of a cause.
- **Weekdays:** no difference between weekends (22.4 μg/m³) and weekdays (22.9); the data show no weekend effect.
- **Wind:** on calm days (under 5 km/h) the mean PM2.5 was 42.4 μg/m³, on windy days (over 10 km/h) 13.4. This is an association, not proof of a cause.
- **Two cities:** on the same 93 days Warsaw averaged 21.7 μg/m³ and Krakow 26.9; the two series move together (correlation 0.78).
- **Forecast:** a model with weather did **not clearly beat** the baseline "tomorrow equals today": in a walk-forward test on 42 days the gain was 0.4 μg/m³ MAE with a range that includes 0.

All numbers are model values (CAMS via Open-Meteo) for about three months in autumn. See [Limitations](#limitations).

See [PLAN.md](PLAN.md) for the 30-day plan this project followed.

## Data

Source: [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api).

- **What the numbers are:** model output from the CAMS European air quality forecast
  (Copernicus), not measurements from sensors on the ground. Resolution is about 11 km,
  hourly.
- **Pollutants:** PM10 and PM2.5, in μg/m³.
- **Location:** Krakow (latitude 50.0647, longitude 19.9450).
- **Time zone:** Europe/Warsaw.
- **Limit of one request:** the API returns up to 92 past days (`past_days`).

Attribution: CAMS European air quality forecasts, ENSEMBLE data, via Open-Meteo.
The API is free for non-commercial use; this is a portfolio project.

## Findings

**PM2.5 by hour of the day** (93 days, 21 August to 21 November 2026, hourly model values):

- The lowest average is at 13:00 (11.2 μg/m³) and the highest at 21:00 (36.2 μg/m³), more than three times higher.
- In the evening the mean is clearly above the median (21:00: mean 36.2, median 29.8), so a few very polluted days pull the average up.
- Limits: this is model output (not sensor measurements), covers only late summer and autumn, and says nothing about winter yet. Explanations such as heating or traffic are not tested here.

![PM2.5 by hour of the day](images/pm25_by_hour.png)

**PM2.5 by month** (mean of daily means, complete days only):

- September 13.3, October 27.8, November 36.1 μg/m³: the level rose almost threefold from September to November.
- August (9.0, only 11 of 31 days) and November (21 of 30 days) are partial months, so the September-October comparison is the most reliable.

![PM2.5 by month](images/pm25_by_month.png)

**PM2.5 by day of the week, and weekends vs weekdays** (93 complete days, 21 August to 21 November; 13 or 14 days for each weekday):

| Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|---|---|---|---|---|---|---|
| 25.9 | 23.7 | 22.2 | 24.5 | 18.6 | 20.7 | 24.2 |

- Weekend days average 22.4 μg/m³ and weekdays 22.9 (difference -0.5, permutation test p = 0.89). Dividing every day by the mean of the 7 days around it, to remove the strong rise from summer to autumn, gives 0.98 against 0.99 (p = 0.81). **These data show no weekend effect.**
- The weekday means differ by up to 7 μg/m³ (Monday highest, Friday lowest), but each rests on 13 or 14 days in a period with a strong seasonal rise, so this should not be read as a weekly pattern.
- Limits: model data, one point, about three months; Polish public holidays are not treated separately; neighbouring days are not independent. Report: [reports/weekend.md](reports/weekend.md).

![PM2.5 by day of the week](images/pm25_by_weekday.png)

**Days above the WHO guideline and EU limits** (93 complete days, daily means):

| Pollutant | Threshold, μg/m³ | Days above | Share |
|---|---|---|---|
| PM2.5 | 15 (WHO 2021) | 57 of 93 | 61 % |
| PM2.5 | 25 (EU, from 2030) | 27 of 93 | 29 % |
| PM10 | 45 (WHO 2021, EU from 2030) | 18 of 93 | 19 % |
| PM10 | 50 (EU today) | 13 of 93 | 14 % |

- This compares model values with thresholds. It is not a legal assessment: the EU limits allow a number of exceedance days per year (35 today, 18 from 2030 for PM10; 18 for PM2.5 from 2030) and are checked at monitoring stations.

![Share of days above the thresholds](images/days_above_limits.png)

**PM2.5 and wind** (72 complete days from 10 September, when the weather data starts; daily means):

| Wind | Mean PM2.5, μg/m³ | Median | Days |
|---|---|---|---|
| calm (< 5 km/h) | 42.4 | 37.6 | 11 |
| light (5-10 km/h) | 27.0 | 22.7 | 46 |
| windy (> 10 km/h) | 13.4 | 11.4 | 15 |

- The calmer the day, the higher the PM2.5: on calm days the mean is about three times the mean on windy days.
- The calm and windy groups are small (11 and 15 days), so the exact numbers should not be over-interpreted.
- This is an association, not proof of a cause, and it covers only autumn.

![PM2.5 and weather](images/pm25_vs_weather.png)

**PM2.5 by hour of the day and month** (Krakow, hourly means; August and November are partial months):

- The daily shape is the same in every month: lowest around 13:00-14:00, highest at 21:00-22:00.
- The evening peak grows with the season: at 21:00 the mean is 11 μg/m³ in August, 20 in September, 44 in October and 61 in November; the evening is about 3 to 3.6 times higher than the afternoon minimum in September, October and November.

![Heatmap of PM2.5 by hour and month](images/heatmap_hour_month.png)

**The ten worst days** (daily mean PM2.5, with the weather of the same day; 72 complete days with weather, average PM2.5 26.5 μg/m³):

- The worst day was 9 November (91.4 μg/m³), followed by 8 November (72.0) and 10 November (61.1). Seven of the ten days are in November and the other three in October; 6 to 10 November are five worst days in a row, which looks like one long smog episode.
- All ten days had wind below the average of the 72 days (3.6 to 7.1 km/h against 7.7), and seven of ten had humidity above the average (76.9 %).
- Temperature does not tell one story: six of the days were at 1 to 3 °C, two at about 7.5 °C and two early-October days at about 15 °C.
- Full table: [reports/worst_days.md](reports/worst_days.md).

**Heating season vs the other days** (93 complete days, 21 August to 21 November; heating season assumed to start on 15 October):

| Group | Days | Mean, μg/m³ | Median, μg/m³ |
|---|---|---|---|
| Other days (before 15 October) | 55 | 15.7 | 13.8 |
| Heating season (from 15 October) | 38 | 33.0 | 28.4 |

- The difference of the means is +17.3 μg/m³ (permutation test, 10,000 shuffles: p = 0.0001).
- This does **not** show that heating is the cause. The two groups are also late summer against late autumn, so temperature, wind and day length differ as well; neighbouring days are not independent, so the real uncertainty is larger than the p-value suggests; the heating start date is an assumption and the data covers only the first weeks of the season.

![PM2.5 in the heating season and other days](images/heating_vs_rest.png)

**Krakow and Warsaw** (93 days from 2 September to 3 December 2026, days complete in both cities, daily means of PM2.5):

| | Krakow | Warsaw |
|---|---|---|
| Mean of daily means, μg/m³ | 26.9 | 21.7 |
| Days above the WHO guideline (15 μg/m³) | 66 | 59 |

- On average Warsaw was 5.3 μg/m³ lower than Krakow, and it was higher than Krakow on 30 % of the days.
- The two daily series move together (correlation 0.78): the polluted and the clean periods mostly come at the same time in both cities.
- The gap is largest in the polluted periods (November: Krakow 33.0, Warsaw 26.5).
- Limits: model values for one point in each city centre, not station measurements; December has only 3 days; neighbouring days are not independent. Why the cities differ (weather, heating, location of the model grid point) is not tested here.

![PM2.5 in Krakow and Warsaw](images/city_comparison.png)

**Baseline forecast "tomorrow equals today"** (daily mean PM2.5, 92 days per city, 3 September to 3 December 2026):

| City | MAE, μg/m³ | RMSE, μg/m³ | MAE as % of the mean | Days on the right side of the WHO guideline |
|---|---|---|---|---|
| Krakow | 9.2 | 14.1 | 34 % | 77 % |
| Warsaw | 6.7 | 8.9 | 31 % | 82 % |

- Predicting tomorrow with today's value is wrong by about a third of the average level, and by more in Krakow, where the day-to-day changes are bigger.
- This is the bar a model has to beat on the same days (see the next block). Model data, three months only.

**Forecast model vs the baseline** (Krakow, tomorrow's daily mean PM2.5; weather exists only from 10 September to 21 November, so 72 days can be used):

| Test | Baseline "tomorrow = today" | Linear, PM2.5 only | Linear, PM2.5 + weather |
|---|---|---|---|
| One split: 22 test days (31 Oct - 21 Nov), MAE | 12.9 | 12.0 | 10.7 |
| Walk-forward: 42 days, MAE | 10.6 | 10.6 | 10.2 |
| Walk-forward: days better than the baseline | - | 64 % | 50 % |
| Gain in MAE vs the baseline, rough 95 % range | - | 0.0 (-1.5 to 0.8) | 0.4 (-1.0 to 1.5) |

- **The model does not clearly beat the simple rule.** On the one split of 22 days the weather model looks better (10.7 vs 12.9), but a walk-forward test on 42 days shrinks the gain to 0.4 μg/m³, and the range of the gain includes 0. These data do not show that the model is better.
- The weather model forecast better than the baseline on only half of the days, so a small average gain comes from a few days, not from a steady improvement.
- The single split was favourable for the model: a different 22-day window would give different numbers. This is why the walk-forward test was added.
- What could change the picture: a longer history (a full year with all seasons), weather forecasts for tomorrow instead of today's weather, and better models. None of this is tested here.
- Limits: one city, model data, about three months, one heating-season start.

## Limitations

- **Model data, not measurements.** Values are CAMS model output at about 11 km resolution for one point in each city centre, not readings from monitoring stations. They can differ from what a station in a street measures.
- **Short period.** Air quality covers about three months (2 September to 3 December 2026) and weather 10 September to 21 November. There is no full year, so nothing is said about winter averages, annual limits or year-to-year change.
- **Partial months.** The first and last months in the monthly table are incomplete and are marked as such.
- **Association, not cause.** The link between wind and PM2.5, and the difference between the cities, are not tested for causes (heating, traffic, geography).
- **Small samples.** Some groups have only 11 to 15 days, and neighbouring days are not independent, so differences of a few μg/m³ should not be over-interpreted.
- **Forecast.** One city, a linear model and a simple walk-forward test; the result "does not clearly beat the baseline" may change with a longer history.
- **Not a legal assessment.** Comparisons with WHO and EU thresholds use model values; official limits are checked at stations.
- **Scheduling.** The launchd job needs the Mac to be on at least sometimes and has been written for macOS only.
- **Heating season.** The start date (15 October) is an assumption, and the comparison cannot separate heating from the season itself.

## Sources of the thresholds

Thresholds are for 24-hour means in μg/m³. Checked on 25 November 2026.

| Pollutant | WHO guideline 2021 | EU limit today (Directive 2008/50/EC) | EU limit from 2030 (Directive (EU) 2024/2881) |
|---|---|---|---|
| PM2.5 | 15 | none for 24 h | 25 (max. 18 days per year) |
| PM10 | 45 | 50 (max. 35 days per year) | 45 (max. 18 days per year) |

- WHO values: WHO Global Air Quality Guidelines 2021, as listed by [DieselNet](https://dieselnet.com/news/2021/09who.php); also [COMEAP statement](https://www.gov.uk/government/publications/comeap-statement-response-to-who-air-quality-guidelines-2021/comeap-statement-response-to-publication-of-the-world-health-organization-air-quality-guidelines-2021) (annual values).
- EU values: [EEA Air quality status report 2025, benchmark against Directive (EU) 2024/2881](https://www.eea.europa.eu/en/analysis/publications/air-quality-status-report-2025/benchmark-analysis-against-the-standards-in-the-revised-directive-eu-2024-2881); the directive: [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2024/2881/oj).
- Annual limits are not compared, because the data covers only a few months.

## How to run

```
python3 -m venv .venv && source .venv/bin/activate
pip3 install -r requirements.txt
python3 src/update.py       # download only the missing days (air quality + weather), save to SQLite
python3 -m pytest           # run the tests
```

`update.py` looks at the newest hour in each table and downloads only the days that are missing
(7 days on the first run, at most 92). The log is also written to `logs/update.log`.
Requests are repeated up to 3 times if the network or the server has a short problem.

The steps can also be run one by one:

```
python3 src/extract.py --past-days 30   # raw JSON to data/raw/
python3 src/transform.py                # clean the data and print a summary
python3 src/load.py                     # load the raw files into data/air_quality.db
python3 src/weather.py --past-days 11   # weather into the second table
python3 src/cities.py --past-days 92    # Krakow and Warsaw into city_air_quality
python3 src/compare_cities.py           # chart and report for the two cities
```

## Automatic daily collection

`python3 src/collect.py` updates all three datasets (air quality and weather for Krakow, and the `city_air_quality`
table for Krakow and Warsaw), downloading only the days that are missing. If one source fails, the others are still
updated, the error is written to `logs/collect.log` and the exit code is 1, so a failed run is not silent.

On a Mac the job can be scheduled with launchd (every day at 08:10; if the Mac was asleep, launchd runs the job after it wakes up):

```
./scripts/install_schedule.sh            # install
launchctl kickstart -k gui/$(id -u)/com.krakow-air-quality.collect   # run once now, then read logs/collect.log
./scripts/install_schedule.sh --remove   # remove
```

- Why launchd and not cron: cron skips a run if the Mac is asleep at that time; launchd catches up.
- Why not GitHub Actions: the database file is not stored in Git (`*.db` is ignored), and a cloud job would have no database to update.
- Limits: the Mac has to be on at least sometimes, and the data stays on this computer. macOS may ask for permission to use the Documents folder; if `logs/launchd.err.log` says "Operation not permitted", give the job access in System Settings > Privacy & Security.
- Missing days are filled by the next run, because every run starts from the newest hour already in the database (at most 92 days back, which is what the API allows).

## Project structure

| File in `src/` | What it does |
|---|---|
| `extract.py`, `weather.py`, `cities.py` | Download air quality (Krakow), weather (Krakow) and air quality for several cities from Open-Meteo |
| `http_utils.py` | GET request with retries and waiting between attempts |
| `transform.py` | Raw JSON to a clean table (types, missing values, negatives, duplicates) |
| `load.py` | Create the SQLite tables and load the data without duplicates |
| `update.py`, `backfill.py` | Daily incremental update and the first loading of the maximum history |
| `collect.py` | The daily collection of all three datasets (run by the scheduler); `scripts/` and `scheduling/` hold the launchd job |
| `quality.py` | Data quality report |
| `hourly.py`, `patterns.py`, `heatmap.py` | PM2.5 by hour, weekday, month and the hour-month heatmap |
| `weekend.py` | Weekend vs weekdays: raw and relative to the surrounding week, with a permutation test |
| `limits.py` | Days above the WHO and EU thresholds |
| `weather_corr.py`, `worst_days.py`, `heating.py` | Weather, the worst days and the heating season |
| `views.py` | SQL views (daily average, 7-day rolling average) |
| `compare_cities.py` | Krakow and Warsaw compared on the same days |
| `logging_setup.py` | The log format shared by the scripts |
| `dashboard_data.py` | Read-only database access for the dashboard (the page itself is `dashboard/app.py`) |
| `forecast.py` | Baseline forecast (tomorrow = today) and its error (MAE, RMSE) |
| `model.py` | Linear model for tomorrow's PM2.5 from today's PM2.5 and weather, time-ordered train/test split (results: see Findings) |
| `evaluate_model.py` | Honest comparison of the models with the baseline: split test, walk-forward test and a bootstrap range of the gain |

SQL queries are in `sql/`, tests in `tests/` (one test file per module), reports in `reports/`, charts in `images/`.

## Dashboard

```
pip install -r requirements.txt
streamlit run dashboard/app.py
```

The page only reads from `data/air_quality.db` (the connection is read-only). It has a city and a pollutant
selector, key numbers (latest hour, mean, highest hour) and a chart of the last 24 hours in the database
with the WHO 24-hour guideline. "Last" means the newest hours in the database, not necessarily today:
refresh the data with `python3 src/cities.py --past-days 7`. Below it, the sidebar filters (cities to compare and a date range) control a chart and a table of daily means;
only complete days (24 hourly values) are used.

At the bottom there is a heatmap of the mean value for every hour of the day and every month for the selected city and pollutant (the same picture as `images/heatmap_hour_month.png`, but for any city and pollutant). The first and last months are partial, so the number of days is written under each month name.

## Database

SQLite file `data/air_quality.db` (not stored in the repository, created on the first run):

| Table | Columns | Primary key |
|---|---|---|
| `air_quality` | time, pollutant, value, unit, loaded_at | (time, pollutant) |
| `weather` | time, variable, value, unit, loaded_at | (time, variable) |

Loading the same hour twice replaces the row, so repeated runs never create duplicates.

`python3 src/cities.py --past-days 92` loads Krakow and Warsaw into a third table, `city_air_quality`
(city, time, pollutant, value, unit, loaded_at; primary key city + time + pollutant), so the two cities can
be compared with one SQL query. The existing `air_quality` table is not changed. The Warsaw data comes from
the same Open-Meteo / CAMS model as the Krakow data (model output at the city centre, not station measurements).

`python3 src/backfill.py` loads the maximum history (92 past days). In my run, air quality starts on
21 August 2026 and weather on 10 September 2026, so the two tables overlap only from 10 September.
