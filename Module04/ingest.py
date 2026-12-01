"""Idempotently ingest the Module 4 sample CSV into edge.db."""

import csv
import sqlite3
from pathlib import Path


DB = Path(__file__).with_name("edge.db")
CSV_PATH = Path(__file__).with_name("readings.csv")
EXPECTED_FIELDS = ["sensor_id", "ts", "value", "interval_s"]
UPSERT = """
INSERT INTO reading(sensor_id, ts, value, interval_s)
VALUES (?, ?, ?, ?)
ON CONFLICT(sensor_id, ts) DO UPDATE SET
    value = excluded.value,
    interval_s = excluded.interval_s
WHERE reading.value IS NOT excluded.value
   OR reading.interval_s IS NOT excluded.interval_s
"""


def load_rows() -> list[tuple[int, str, float, int]]:
    with CSV_PATH.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != EXPECTED_FIELDS:
            raise ValueError(f"Expected CSV columns {EXPECTED_FIELDS}, got {reader.fieldnames}")
        return [
            (
                int(row["sensor_id"]),
                row["ts"],
                float(row["value"]),
                int(row["interval_s"]),
            )
            for row in reader
        ]


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run setup.sql and triggers.sql first")
    rows = load_rows()

    with sqlite3.connect(DB) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("SQLite foreign-key enforcement is not enabled")
        before = connection.execute("SELECT COUNT(*) FROM reading").fetchone()[0]
        cursor = connection.executemany(UPSERT, rows)
        connection.commit()
        after = connection.execute("SELECT COUNT(*) FROM reading").fetchone()[0]

    print(
        f"CSV rows={len(rows)}, inserted/updated={cursor.rowcount}, "
        f"reading rows before={before}, after={after}"
    )


if __name__ == "__main__":
    main()
