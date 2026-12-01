"""Inspect and run the overnight spindle-load query from the module exercise."""

import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().with_name("telemetry.sqlite3")
QUERY = """
SELECT machine, ROUND(AVG(spindle_load), 2) AS avg_load
FROM readings
WHERE strftime('%H', ts) >= '18'
GROUP BY machine
ORDER BY avg_load DESC
"""
CORRECTED_QUERY = """
SELECT machine, ROUND(AVG(spindle_load), 2) AS avg_load
FROM readings
WHERE time(ts) > '18:00:00'
GROUP BY machine
ORDER BY avg_load DESC
"""


def main() -> None:
    with sqlite3.connect(DB_PATH) as connection:
        print("EXPLAIN QUERY PLAN")
        for row in connection.execute(f"EXPLAIN QUERY PLAN {QUERY}"):
            print(row)

        print("\nOvernight spindle load")
        for row in connection.execute(QUERY):
            print(row)

        print("\nCorrected strict-boundary result")
        for row in connection.execute(CORRECTED_QUERY):
            print(row)

        boundary_count = connection.execute(
            "SELECT COUNT(*) FROM readings WHERE time(ts) = '18:00:00'"
        ).fetchone()[0]
        loose_like_count = connection.execute(
            "SELECT COUNT(*) FROM readings WHERE ts LIKE '%18%'"
        ).fetchone()[0]
        correct_count = connection.execute(
            "SELECT COUNT(*) FROM readings WHERE time(ts) > '18:00:00'"
        ).fetchone()[0]
        print(f"\nRows exactly at 18:00:00: {boundary_count}")
        print(f"Rows strictly after 18:00:00: {correct_count}")
        print(f"Rows matched by incorrect LIKE '%18%': {loose_like_count}")


if __name__ == "__main__":
    main()
