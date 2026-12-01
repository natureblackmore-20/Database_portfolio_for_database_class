PRAGMA foreign_keys = ON;

CREATE UNIQUE INDEX IF NOT EXISTS ux_reading_sensor_ts
    ON reading(sensor_id, ts);

CREATE TABLE IF NOT EXISTS alarm (
    alarm_id INTEGER PRIMARY KEY,
    sensor_id INTEGER NOT NULL REFERENCES sensor(sensor_id),
    ts TEXT NOT NULL,
    value REAL NOT NULL,
    reason TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS audit (
    audit_id INTEGER PRIMARY KEY,
    reading_id INTEGER NOT NULL,
    old_value REAL,
    new_value REAL,
    changed_at TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;

CREATE TRIGGER IF NOT EXISTS trg_vib_alarm
AFTER INSERT ON reading
FOR EACH ROW
WHEN NEW.value > 2.0
 AND (SELECT metric FROM sensor WHERE sensor_id = NEW.sensor_id) = 'vib_rms'
BEGIN
    INSERT INTO alarm(sensor_id, ts, value, reason)
    VALUES (NEW.sensor_id, NEW.ts, NEW.value, 'vibration over 2.0 mm/s');
END;

CREATE TRIGGER IF NOT EXISTS trg_reading_audit
AFTER UPDATE OF value ON reading
FOR EACH ROW
WHEN OLD.value IS NOT NEW.value
BEGIN
    INSERT INTO audit(reading_id, old_value, new_value)
    VALUES (NEW.reading_id, OLD.value, NEW.value);
END;

CREATE TRIGGER IF NOT EXISTS trg_audit_no_update
BEFORE UPDATE ON audit
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, 'audit rows are immutable');
END;

CREATE TRIGGER IF NOT EXISTS trg_audit_no_delete
BEFORE DELETE ON audit
FOR EACH ROW
BEGIN
    SELECT RAISE(ABORT, 'audit rows are immutable');
END;
