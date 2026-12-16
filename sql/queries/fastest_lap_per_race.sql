-- Har race ka fastest lap, driver ke naam ke saath (2024 season)
WITH fastest AS (
    SELECT session_key, MIN(lap_duration) AS best
    FROM laps
    GROUP BY session_key
)
SELECT s.location, d.full_name, l.lap_number, l.lap_duration
FROM fastest f
JOIN laps l     ON l.session_key = f.session_key
               AND l.lap_duration = f.best
JOIN drivers d  ON d.session_key = l.session_key
               AND d.driver_number = l.driver_number
JOIN sessions s ON s.session_key = l.session_key
ORDER BY s.date_start;
