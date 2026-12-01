-- Run against Module01/telemetry.sqlite3.

-- 1. How many readings per machine?
SELECT machine, COUNT(*) AS n
FROM readings
GROUP BY machine
ORDER BY machine;

-- 2. What was the peak vibration per machine?
SELECT machine, MAX(vib_rms) AS peak_vib
FROM readings
GROUP BY machine
ORDER BY machine;

-- 3. How many readings exceeded a 2.0 mm/s vibration alarm?
SELECT COUNT(*) AS alarm_readings
FROM readings
WHERE vib_rms > 2.0;

-- 4. Mean spindle load for readings strictly after 18:00.
SELECT machine, ROUND(AVG(spindle_load), 2) AS avg_load
FROM readings
WHERE time(ts) > '18:00:00'
GROUP BY machine
ORDER BY avg_load DESC;
