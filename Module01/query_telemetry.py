"""Run the Module 1 dashboard queries using SQLite bound parameters."""

import sqlite3
import time
from pathlib import Path


DB_PATH = Path(__file__).resolve().with_name("telemetry.sqlite3")


def run_query(
    connection: sqlite3.Connection,
    title: str,
    sql: str,
    parameters: tuple[object, ...] = (),
) -> list[tuple[object, ...]]:
    started = time.perf_counter()
    rows = connection.execute(sql, parameters).fetchall()
    elapsed_ms = (time.perf_counter() - started) * 1_000
    print(f"\n{title} ({elapsed_ms:.3f} ms)")
    for row in rows:
        print(*row, sep=": ")
    return rows


def main() -> None:
    with sqlite3.connect(DB_PATH) as connection:
        run_query(
            connection,
            "Readings per machine",
            """
            SELECT machine, COUNT(*) AS n
            FROM readings
            GROUP BY machine
            ORDER BY machine
            """,
        )

        run_query(
            connection,
            "Peak vibration per machine",
            """
            SELECT machine, MAX(vib_rms) AS peak_vib
            FROM readings
            GROUP BY machine
            ORDER BY machine
            """,
        )

        run_query(
            connection,
            "Readings above the 2.0 mm/s alarm",
            "SELECT COUNT(*) FROM readings WHERE vib_rms > ?",
            (2.0,),
        )
        print(f"\nDatabase size: {DB_PATH.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
