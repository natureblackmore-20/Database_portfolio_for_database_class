"""Load the generated telemetry CSV into a local SQLite database."""

import csv
import sqlite3
from pathlib import Path


HERE = Path(__file__).resolve().parent
CSV_PATH = HERE / "telemetry.csv"
DB_PATH = HERE / "telemetry.sqlite3"
EXPECTED_COLUMNS = ["ts", "machine", "temp_c", "vib_rms", "spindle_load"]


def main() -> None:
    if not CSV_PATH.is_file():
        raise FileNotFoundError(
            f"{CSV_PATH} is missing; run generate_telemetry.py first."
        )

    with CSV_PATH.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(
                f"Unexpected CSV columns: {reader.fieldnames!r}; "
                f"expected {EXPECTED_COLUMNS!r}"
            )

        with sqlite3.connect(DB_PATH) as connection:
            connection.execute("DROP TABLE IF EXISTS readings")
            connection.execute(
                """
                CREATE TABLE readings (
                    ts           TEXT NOT NULL,
                    machine      TEXT NOT NULL,
                    temp_c       REAL NOT NULL,
                    vib_rms      REAL NOT NULL,
                    spindle_load REAL NOT NULL
                )
                """
            )
            connection.executemany(
                """
                INSERT INTO readings
                    (ts, machine, temp_c, vib_rms, spindle_load)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    (
                        row["ts"],
                        row["machine"],
                        float(row["temp_c"]),
                        float(row["vib_rms"]),
                        float(row["spindle_load"]),
                    )
                    for row in reader
                ),
            )
            row_count = connection.execute(
                "SELECT COUNT(*) FROM readings"
            ).fetchone()[0]

    print(
        f"Loaded {row_count:,} rows into {DB_PATH.name} "
        f"({DB_PATH.stat().st_size:,} bytes)"
    )


if __name__ == "__main__":
    main()
