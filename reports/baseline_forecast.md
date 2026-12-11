# Baseline forecast: tomorrow equals today

Forecast of the daily mean PM2.5 for the next day = the daily mean of today. Days with a complete previous day, 2026-09-03 to 2026-12-03.

| City | Days | Mean PM2.5 | MAE | RMSE | MAE as % of the mean | Right side of the WHO guideline (15) |
|---|---|---|---|---|---|---|
| Krakow | 92 | 27.1 | 9.2 | 14.1 | 34 % | 77 % |
| Warsaw | 92 | 21.8 | 6.7 | 8.9 | 31 % | 82 % |

MAE and RMSE are in μg/m³. A model is useful only if it makes smaller errors than this rule on the same days.
Model data (Open-Meteo / CAMS), one point per city; about three months of days.
