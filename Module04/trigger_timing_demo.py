"""Contrast an AFTER alarm with a BEFORE trigger that rejects a reading."""

import sqlite3
from pathlib import Path


MODULE_DIR = Path(__file__).parent


def main() -> None:
    connection = sqlite3.connect(":memory:")
    connection.executescript(
        (MODULE_DIR / "setup.sql").read_text(encoding="utf-8")
    )
    connection.executescript(
        (MODULE_DIR / "triggers.sql").read_text(encoding="utf-8")
    )
    connection.execute("DROP TRIGGER trg_vib_alarm")
    connection.execute(
        """
        CREATE TRIGGER trg_vib_reject
        BEFORE INSERT ON reading
        FOR EACH ROW
        WHEN NEW.value > 2.0
         AND (SELECT metric FROM sensor WHERE sensor_id = NEW.sensor_id) = 'vib_rms'
        BEGIN
            SELECT RAISE(ABORT, 'vibration over 2.0 mm/s');
        END
        """
    )

    insert_sql = """
    INSERT INTO reading(sensor_id, ts, value, interval_s)
    VALUES (2, '2026-03-01 09:00:00', 2.7, 1)
    """
    try:
        connection.execute(insert_sql)
    except sqlite3.IntegrityError as error:
        print(f"BEFORE policy rejected the reading: {error}")
    else:
        raise AssertionError("BEFORE rejection trigger unexpectedly accepted the row")
    print(
        "After BEFORE rejection:",
        "readings=",
        connection.execute("SELECT COUNT(*) FROM reading").fetchone()[0],
        "alarms=",
        connection.execute("SELECT COUNT(*) FROM alarm").fetchone()[0],
    )

    connection.execute("DROP TRIGGER trg_vib_reject")
    connection.executescript(
        (MODULE_DIR / "triggers.sql").read_text(encoding="utf-8")
    )
    connection.execute(insert_sql)
    print(
        "After AFTER alarm:",
        "readings=",
        connection.execute("SELECT COUNT(*) FROM reading").fetchone()[0],
        "alarms=",
        connection.execute("SELECT COUNT(*) FROM alarm").fetchone()[0],
    )
    connection.close()


if __name__ == "__main__":
    main()
