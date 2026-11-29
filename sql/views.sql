-- Day 15: SQL views on top of the air_quality table.
-- Run with:  python3 src/views.py   (creates the views and prints the latest rows)

-- 1) Daily average per pollutant. Only COMPLETE days (24 hourly values) are included,
--    so the unfinished current day does not distort the numbers.
CREATE VIEW IF NOT EXISTS daily_air AS
SELECT
    date(time)              AS day,
    pollutant,
    ROUND(AVG(value), 2)    AS avg_value,
    COUNT(*)                AS hours
FROM air_quality
GROUP BY date(time), pollutant
HAVING COUNT(*) = 24;

-- 2) 7-day rolling average (window function): for every day, the mean of that day and the 6 days before it.
--    days_in_window shows how many days were really averaged (less than 7 at the start of the data
--    and after a gap in the data).
CREATE VIEW IF NOT EXISTS daily_air_rolling AS
SELECT
    day,
    pollutant,
    avg_value,
    ROUND(AVG(avg_value) OVER w, 2) AS rolling_7d_avg,
    COUNT(*)             OVER w     AS days_in_window
FROM daily_air
WINDOW w AS (
    PARTITION BY pollutant
    ORDER BY day
    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
);
