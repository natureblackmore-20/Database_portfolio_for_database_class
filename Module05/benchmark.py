"""Compare warm normalized and denormalized dashboard queries."""

from pathlib import Path
import sqlite3
from statistics import median
from time import perf_counter


DB = Path(__file__).with_name("studio.db")
QUERIES = {
    "normalized": """
        SELECT m.machine_id, m.site, j.technician,
               SUM(p.part_price) AS cost
        FROM job AS j
        JOIN machine AS m ON m.machine_id = j.machine_id
        JOIN job_part AS jp ON jp.job_id = j.job_id
        JOIN part AS p ON p.part_no = jp.part_no
        WHERE j.done_on >= date('2026-03-01')
        GROUP BY m.machine_id, m.site, j.technician
    """,
    "denormalized": """
        SELECT machine_id, site, technician, SUM(part_price) AS cost
        FROM report_jobpart
        WHERE done_on >= date('2026-03-01')
        GROUP BY machine_id, site, technician
    """,
}


def explain(connection: sqlite3.Connection, query: str) -> list[str]:
    return [
        row[3]
        for row in connection.execute("EXPLAIN QUERY PLAN " + query)
    ]


def time_query(connection: sqlite3.Connection, query: str) -> float:
    started = perf_counter()
    connection.execute(query).fetchall()
    elapsed_ms = (perf_counter() - started) * 1000
    return elapsed_ms


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run setup.sql and report.sql first")

    with sqlite3.connect(DB) as connection:
        results = {
            name: connection.execute(query).fetchall()
            for name, query in QUERIES.items()
        }
        if sorted(results["normalized"]) != sorted(results["denormalized"]):
            raise AssertionError("The normalized and denormalized reports differ")

        print(f"SQLite runtime: {sqlite3.sqlite_version}")
        print(f"Matching report groups: {len(results['normalized'])}")
        for name, query in QUERIES.items():
            print(f"{name} plan:")
            for line in explain(connection, query):
                print(" ", line)

        for query in QUERIES.values():
            connection.execute(query).fetchall()

        timings = {"normalized": [], "denormalized": []}
        for _ in range(3):
            for name in ("normalized", "denormalized"):
                timings[name].append(time_query(connection, QUERIES[name]))

        for name in ("normalized", "denormalized"):
            values = timings[name]
            print(
                f"{name} warm runs_ms={[round(value, 3) for value in values]} "
                f"median_ms={median(values):.3f}"
            )


if __name__ == "__main__":
    main()
