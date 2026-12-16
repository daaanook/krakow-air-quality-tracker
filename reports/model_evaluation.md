# Model evaluation: Krakow, tomorrow's daily mean PM2.5

Features: today's PM2.5 and today's daily mean temperature, humidity and wind. All errors are in μg/m³ on days the models did not see when they were fitted.

## Test 1: one split (50 training days up to 2026-10-30, 22 test days 2026-10-31 to 2026-11-21)

| Forecast | Days | MAE | RMSE |
|---|---|---|---|
| Tomorrow = today (baseline) | 22 | 12.9 | 15.3 |
| Linear, today's PM2.5 only | 22 | 12.0 | 14.8 |
| Linear, PM2.5 + weather | 22 | 10.7 | 13.8 |

## Test 2: walk-forward (every day is forecast by a model fitted on all earlier days, first 30 days only for fitting)

| Forecast | Days | MAE | RMSE | Days better than the baseline |
|---|---|---|---|---|
| Tomorrow = today (baseline) | 42 | 10.6 | 13.5 | - |
| Linear, today's PM2.5 only | 42 | 10.6 | 13.3 | 64 % |
| Linear, PM2.5 + weather | 42 | 10.2 | 13.2 | 50 % |

Gain in MAE compared with the baseline (positive = the model is better), with a rough 95 % range from a block bootstrap:

- Linear, today's PM2.5 only: 0.0 (range -1.5 to 0.8)
- Linear, PM2.5 + weather: 0.4 (range -1.0 to 1.5)

If the range includes 0, the data do not show that the model is better than the baseline.
Limits: one city, model data, weather only for part of the period, a few dozen days; days next to each other are not independent.
