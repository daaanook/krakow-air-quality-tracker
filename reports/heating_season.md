# Heating season vs other days (PM2.5)

Complete days from 2026-08-21 to 2026-11-21. Heating season assumed: 15 October - 14 April.

| Group | Days | Mean, μg/m³ | Median, μg/m³ |
|---|---|---|---|
| Other days | 55 | 15.7 | 13.8 |
| Heating season | 38 | 33.0 | 28.4 |

Difference of means (heating - other): +17.3 μg/m³.
Permutation test (10,000 shuffles, two-sided): p = 0.0001.

## How to read this

- The p-value is the share of random relabellings of the days that give a difference at least as large as the real one.
- Neighbouring days are not independent (smog episodes last several days), so the real uncertainty is larger than the p-value suggests.
- The groups also differ in temperature, wind and day length, so this does not prove that heating alone is the cause.
- The heating season dates are an assumption; the data covers only the first weeks of the season.
