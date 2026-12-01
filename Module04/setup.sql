PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS audit;
DROP TABLE IF EXISTS alarm;
DROP TABLE IF EXISTS reading;
DROP TABLE IF EXISTS sensor;

CREATE TABLE sensor (
    sensor_id INTEGER PRIMARY KEY,
    machine_id TEXT NOT NULL,
    metric TEXT NOT NULL CHECK (metric IN ('temp_c', 'vib_rms', 'spindle_load')),
    unit TEXT NOT NULL,
    UNIQUE (machine_id, metric)
) STRICT;

CREATE TABLE reading (
    reading_id INTEGER PRIMARY KEY,
    sensor_id INTEGER NOT NULL REFERENCES sensor(sensor_id),
    ts TEXT NOT NULL,
    value REAL NOT NULL,
    interval_s INTEGER NOT NULL CHECK (interval_s > 0),
    energy_j REAL GENERATED ALWAYS AS (value * interval_s) VIRTUAL,
    CHECK (value >= -273.15 AND value <= 5000)
) STRICT;

INSERT INTO sensor(sensor_id, machine_id, metric, unit) VALUES
    (1, 'cnc-01', 'temp_c', 'degC'),
    (2, 'cnc-01', 'vib_rms', 'mm/s'),
    (3, 'cnc-01', 'spindle_load', 'percent');
