# Weekend vs weekdays (PM2.5)

Complete days from 2026-08-21 to 2026-11-21. Permutation test with 10,000 shuffles, two-sided.

| Check | Weekend days | Weekdays | Weekend mean | Weekday mean | Difference | p-value |
|---|---|---|---|---|---|---|
| Daily mean PM2.5, μg/m³ | 27 | 66 | 22.4 | 22.9 | -0.5 | 0.889 |
| Relative to the 7 days around it (1.00 = same as the week) | 24 | 63 | 0.98 | 0.99 | -0.02 | 0.808 |

How to read this:

- A p-value is the share of random relabellings of the days that give a difference at least as large as the real one. A large p-value means that the data are compatible with no weekend effect.
- Neighbouring days are not independent, so the real uncertainty is larger than the p-value suggests.
- Model data (CAMS) for one point in Krakow, about three months in autumn; Polish holidays are not treated separately.
