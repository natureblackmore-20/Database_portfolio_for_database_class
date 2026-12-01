.print 'Enable FK checks for this CLI connection'
PRAGMA foreign_keys = ON;
.headers on
.mode column

INSERT INTO reading(sensor_id, ts, value, interval_s)
VALUES (2, '2026-03-01 09:00:00', 2.7, 1);

UPDATE reading
SET value = 1.4
WHERE sensor_id = 2 AND ts = '2026-03-01 09:00:00';

SELECT alarm_id, sensor_id, ts, value, reason
FROM alarm
WHERE ts = '2026-03-01 09:00:00';

SELECT audit_id, reading_id, old_value, new_value, changed_at
FROM audit
WHERE reading_id = (
    SELECT reading_id
    FROM reading
    WHERE sensor_id = 2 AND ts = '2026-03-01 09:00:00'
);
