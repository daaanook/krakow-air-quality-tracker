-- Day 20: daily mean PM2.5 / PM10 for every city (table city_air_quality).
-- Only complete days (24 hourly values) are used, so a half-loaded day cannot distort the mean.

SELECT
    city,
    pollutant,
    date(time)          AS day,
    ROUND(AVG(value), 2) AS avg_value
FROM city_air_quality
GROUP BY city, pollutant, date(time)
HAVING COUNT(*) = 24
ORDER BY day, city
