"""Compare the Module 5 report queries in DuckDB using the same SQLite rows."""

import csv
from pathlib import Path
import re
import sqlite3
import tempfile
from statistics import median
from time import perf_counter

import duckdb


DB = Path(__file__).with_name("studio.db")
TABLES = ("machine", "part", "job", "job_part", "report_jobpart")
NORMALIZED = """
    SELECT m.machine_id, m.site, j.technician, SUM(p.part_price) AS cost
    FROM job AS j
    JOIN machine AS m ON m.machine_id = j.machine_id
    JOIN job_part AS jp ON jp.job_id = j.job_id
    JOIN part AS p ON p.part_no = jp.part_no
    WHERE CAST(j.done_on AS DATE) >= DATE '2026-03-01'
    GROUP BY m.machine_id, m.site, j.technician
"""
DENORMALIZED = """
    SELECT machine_id, site, technician, SUM(part_price) AS cost
    FROM report_jobpart
    WHERE CAST(done_on AS DATE) >= DATE '2026-03-01'
    GROUP BY machine_id, site, technician
"""


def export_tables(connection: sqlite3.Connection, folder: Path) -> None:
    for table in TABLES:
        cursor = connection.execute(f"SELECT * FROM {table}")
        path = folder / f"{table}.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([column[0] for column in cursor.description])
            while rows := cursor.fetchmany(10_000):
                writer.writerows(rows)


def time_query(connection: duckdb.DuckDBPyConnection, query: str) -> float:
    started = perf_counter()
    connection.execute(query).fetchall()
    return (perf_counter() - started) * 1000


def explain_summary(connection: duckdb.DuckDBPyConnection, query: str) -> str:
    plan = connection.execute("EXPLAIN " + query).fetchall()[0][1]
    operators = [
        operator
        for operator in ("HASH_JOIN", "HASH_GROUP_BY", "SEQ_SCAN")
        if operator.replace("_", " ") in plan.upper()
    ]
    tables = sorted(set(re.findall(r"Table: memory\.main\.(\w+)", plan)))
    return f"operators={operators}; scanned_tables={tables}"


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run setup.sql and report.sql first")

    duck = duckdb.connect(":memory:")
    with tempfile.TemporaryDirectory(prefix="module05-duckdb-") as directory:
        folder = Path(directory)
        with sqlite3.connect(DB) as sqlite_connection:
            export_tables(sqlite_connection, folder)

        for table in TABLES:
            csv_path = (folder / f"{table}.csv").as_posix()
            duck.execute(
                f"CREATE TABLE {table} AS "
                "SELECT * FROM read_csv_auto(?, header=true)",
                [csv_path],
            )

        normalized_rows = duck.execute(NORMALIZED).fetchall()
        denormalized_rows = duck.execute(DENORMALIZED).fetchall()
        if sorted(normalized_rows) != sorted(denormalized_rows):
            raise AssertionError("DuckDB normalized and denormalized results differ")

        print(f"DuckDB runtime: {duckdb.__version__}")
        print(f"Matching report groups: {len(normalized_rows)}")
        for label, query in (("normalized", NORMALIZED), ("denormalized", DENORMALIZED)):
            print(f"{label} plan: {explain_summary(duck, query)}")

        duck.execute(NORMALIZED).fetchall()
        duck.execute(DENORMALIZED).fetchall()
        timings = {"normalized": [], "denormalized": []}
        for _ in range(3):
            for label, query in (
                ("normalized", NORMALIZED),
                ("denormalized", DENORMALIZED),
            ):
                timings[label].append(time_query(duck, query))

        for label in ("normalized", "denormalized"):
            print(
                f"{label} warm runs_ms="
                f"{[round(value, 3) for value in timings[label]]} "
                f"median_ms={median(timings[label]):.3f}"
            )

    duck.close()


if __name__ == "__main__":
    main()
