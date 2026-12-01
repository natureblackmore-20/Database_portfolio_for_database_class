-- Alternative A: single table with a discriminator and mutually exclusive subtype data.
DROP TABLE IF EXISTS machine_single_table;
CREATE TABLE machine_single_table (
    machine_id INTEGER PRIMARY KEY,
    serial_no TEXT NOT NULL UNIQUE,
    machine_type TEXT NOT NULL CHECK (machine_type IN ('CNC_MILL', 'INJECTION_MOLDER')),
    spindle_count INTEGER,
    clamp_force_kn INTEGER,
    CHECK (
        (machine_type = 'CNC_MILL' AND spindle_count > 0 AND clamp_force_kn IS NULL)
        OR
        (machine_type = 'INJECTION_MOLDER' AND spindle_count IS NULL AND clamp_force_kn > 0)
    )
);

-- Alternative B: base entity plus one-to-one subtype tables.
DROP TABLE IF EXISTS cnc_mill;
DROP TABLE IF EXISTS injection_molder;
DROP TABLE IF EXISTS machine_base;
CREATE TABLE machine_base (
    machine_id INTEGER PRIMARY KEY,
    serial_no TEXT NOT NULL UNIQUE
);

CREATE TABLE cnc_mill (
    machine_id INTEGER PRIMARY KEY REFERENCES machine_base(machine_id),
    spindle_count INTEGER NOT NULL CHECK (spindle_count > 0)
);

CREATE TABLE injection_molder (
    machine_id INTEGER PRIMARY KEY REFERENCES machine_base(machine_id),
    clamp_force_kn INTEGER NOT NULL CHECK (clamp_force_kn > 0)
);
