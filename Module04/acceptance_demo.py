"""Show what SQLite accepts before and after integrity constraints."""

import sqlite3
from pathlib import Path


SETUP_SQL = Path(__file__).with_name("setup.sql")


def rejected(connection: sqlite3.Connection, label: str, sql: str, values: tuple) -> None:
    try:
        connection.execute(sql, values)
    except sqlite3.IntegrityError as error:
        print(f"{label}: rejected: {error}")
    else:
        raise AssertionError(f"{label} unexpectedly succeeded")


def main() -> None:
    default_connection = sqlite3.connect(":memory:")
    default_fk_state = default_connection.execute(
        "PRAGMA foreign_keys"
    ).fetchone()[0]
    default_connection.executescript(
        """
        CREATE TABLE parent(id INTEGER PRIMARY KEY);
        CREATE TABLE child(parent_id INTEGER REFERENCES parent(id));
        INSERT INTO child VALUES (99);
        """
    )
    orphan_count = default_connection.execute(
        "SELECT COUNT(*) FROM child"
    ).fetchone()[0]
    print(
        f"New connection foreign_keys={default_fk_state}; "
        f"orphan child rows accepted={orphan_count}"
    )
    default_connection.close()

    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    print(f"SQLite runtime: {sqlite3.sqlite_version}")

    connection.execute(
        "CREATE TABLE loose(sensor_id INTEGER, metric TEXT, value REAL)"
    )
    connection.executemany(
        "INSERT INTO loose VALUES (?, ?, ?)",
        [
            (1, "temp_c", 9000),
            (1, "temp_c", "hot"),
            (2, "bogus", -500),
        ],
    )
    print("Unconstrained rows (including stored SQLite types):")
    for row in connection.execute(
        "SELECT sensor_id, metric, value, typeof(value) FROM loose"
    ):
        print(" ", row)

    connection.execute(
        """
        CREATE TABLE strict_sample (
            sensor_id INTEGER PRIMARY KEY,
            metric TEXT NOT NULL CHECK (metric IN ('temp_c', 'vib_rms', 'spindle_load')),
            value REAL NOT NULL CHECK (value BETWEEN -273.15 AND 5000)
        ) STRICT
        """
    )
    connection.execute(
        "INSERT INTO strict_sample VALUES (1, 'temp_c', 41.5)"
    )
    print("Constrained sample accepted: sensor_id=1, metric=temp_c, value=41.5")
    rejected(
        connection,
        "domain upper bound",
        "INSERT INTO strict_sample VALUES (?, ?, ?)",
        (2, "temp_c", 9000),
    )
    rejected(
        connection,
        "STRICT REAL type",
        "INSERT INTO strict_sample VALUES (?, ?, ?)",
        (3, "temp_c", "hot"),
    )
    rejected(
        connection,
        "domain metric",
        "INSERT INTO strict_sample VALUES (?, ?, ?)",
        (4, "bogus", 20),
    )
    rejected(
        connection,
        "domain lower bound",
        "INSERT INTO strict_sample VALUES (?, ?, ?)",
        (5, "temp_c", -500),
    )
    rejected(
        connection,
        "primary key",
        "INSERT INTO strict_sample VALUES (?, ?, ?)",
        (1, "vib_rms", 1.0),
    )

    connection.executescript(SETUP_SQL.read_text(encoding="utf-8"))
    connection.execute(
        "INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)",
        (1, "2026-03-01 08:00:00", 41.5, 60),
    )
    generated = connection.execute(
        "SELECT value, interval_s, energy_j FROM reading"
    ).fetchone()
    print(f"Generated column (value, interval_s, energy_j): {generated}")

    rejected(
        connection,
        "CHECK range",
        "INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)",
        (1, "2026-03-01 08:00:01", 9000, 1),
    )
    rejected(
        connection,
        "STRICT REAL type",
        "INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)",
        (1, "2026-03-01 08:00:02", "hot", 1),
    )
    rejected(
        connection,
        "foreign key",
        "INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)",
        (99, "2026-03-01 08:00:03", 40, 1),
    )
    rejected(
        connection,
        "UNIQUE machine_id + metric",
        "INSERT INTO sensor VALUES (?, ?, ?, ?)",
        (4, "cnc-01", "temp_c", "degC"),
    )
    rejected(
        connection,
        "CHECK metric domain",
        "INSERT INTO sensor VALUES (?, ?, ?, ?)",
        (4, "cnc-02", "bogus", "unknown"),
    )
    rejected(
        connection,
        "CHECK interval_s",
        "INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)",
        (1, "2026-03-01 08:00:04", 40, 0),
    )

    connection.execute(
        "CREATE TABLE check_null(value REAL CHECK (value BETWEEN 0 AND 10))"
    )
    connection.execute("INSERT INTO check_null VALUES (NULL)")
    print(
        "CHECK with NULL:",
        connection.execute("SELECT COUNT(*) FROM check_null").fetchone()[0],
        "row accepted because the CHECK expression evaluates to NULL",
    )
    connection.execute(
        "CREATE TABLE not_null_check(value REAL NOT NULL CHECK (value BETWEEN 0 AND 10))"
    )
    rejected(
        connection,
        "NOT NULL (CHECK alone permits NULL)",
        "INSERT INTO not_null_check VALUES (?)",
        (None,),
    )
    connection.close()


if __name__ == "__main__":
    main()
