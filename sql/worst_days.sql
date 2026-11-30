-- Day 16: the ten days with the highest daily mean PM2.5 and the weather on those days.
-- Uses the view daily_air (complete days only, see sql/views.sql).
-- Weather columns are NULL for days without complete weather data (the weather history is shorter).

WITH daily_weather AS (
    SELECT
        date(time)                                                          AS day,
        ROUND(AVG(CASE WHEN variable = 'temperature_2m'       THEN value END), 1) AS temperature,
        ROUND(AVG(CASE WHEN variable = 'wind_speed_10m'       THEN value END), 1) AS wind,
        ROUND(AVG(CASE WHEN variable = 'relative_humidity_2m' THEN value END), 1) AS humidity,
        COUNT(*)                                                            AS values_count
    FROM weather
    GROUP BY date(time)
    HAVING COUNT(*) = 72            -- 24 hours x 3 variables = a complete day
),
worst AS (
    SELECT day, avg_value
    FROM daily_air
    WHERE pollutant = 'pm2_5'
    ORDER BY avg_value DESC
    LIMIT 10
)
SELECT
    worst.day,
    worst.avg_value        AS pm25,
    daily_weather.temperature,
    daily_weather.wind,
    daily_weather.humidity
FROM worst
LEFT JOIN daily_weather ON daily_weather.day = worst.day
ORDER BY worst.avg_value DESC;

-- For comparison: average weather over ALL complete days that have PM2.5 and weather
-- is calculated in src/worst_days.py with the second query below.
--
-- name: all_days_average
WITH daily_weather AS (
    SELECT
        date(time)                                                          AS day,
        AVG(CASE WHEN variable = 'temperature_2m'       THEN value END)     AS temperature,
        AVG(CASE WHEN variable = 'wind_speed_10m'       THEN value END)     AS wind,
        AVG(CASE WHEN variable = 'relative_humidity_2m' THEN value END)     AS humidity
    FROM weather
    GROUP BY date(time)
    HAVING COUNT(*) = 72
)
SELECT
    ROUND(AVG(daily_air.avg_value), 1)  AS pm25,
    ROUND(AVG(temperature), 1)          AS temperature,
    ROUND(AVG(wind), 1)                 AS wind,
    ROUND(AVG(humidity), 1)             AS humidity,
    COUNT(*)                            AS days
FROM daily_air
JOIN daily_weather ON daily_weather.day = daily_air.day
WHERE daily_air.pollutant = 'pm2_5';
