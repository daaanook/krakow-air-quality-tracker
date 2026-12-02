-- Day 18: average PM2.5 for every combination of month and hour of the day (input for the heatmap).
-- :now is a parameter: hours that have not happened yet (forecast) are left out.
-- "days" is the number of days that contributed to the average (it is smaller for partial months).

SELECT
    strftime('%Y-%m', time)                   AS month,
    CAST(strftime('%H', time) AS INTEGER)     AS hour,
    ROUND(AVG(value), 1)                      AS avg_value,
    COUNT(*)                                  AS days
FROM air_quality
WHERE pollutant = 'pm2_5'
  AND time <= :now
GROUP BY month, hour
ORDER BY month, hour;
