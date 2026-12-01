"""Compare equivalent SQLite and DuckDB aggregates on the two-million-row copy."""

import math
from pathlib import Path
import sqlite3
import statistics
import time

import duckdb


HERE = Path(__file__).parent
HISTORY_DB = HERE / "history.db"
PARQUET = HERE / "report_history.parquet"
RUNS = 5

DASHBOARD = """
    SELECT machine_id, site, technician, ROUND(SUM(part_price), 2) AS cost
    FROM {source}
    WHERE done_on >= '2026-01-01'
    GROUP BY machine_id, site, technician
    ORDER BY machine_id, site, technician
"""

MONTHLY_SQLITE = """
    SELECT strftime('%Y-%m', done_on) AS month, machine_id,
           COUNT(DISTINCT job_id) AS jobs, COUNT(*) AS job_part_rows,
           ROUND(SUM(part_price), 2) AS cost
    FROM {source}
    GROUP BY month, machine_id
    ORDER BY month, machine_id
"""

MONTHLY_DUCKDB = """
    SELECT strftime(done_on, '%Y-%m') AS month, machine_id,
           COUNT(DISTINCT job_id) AS jobs, COUNT(*) AS job_part_rows,
           ROUND(SUM(part_price), 2) AS cost
    FROM {source}
    GROUP BY month, machine_id
    ORDER BY month, machine_id
"""


def timed_ms(query) -> float:
    started = time.perf_counter()
    query()
    return (time.perf_counter() - started) * 1000


def assert_equal(sqlite_rows: list[tuple], duckdb_rows: list[tuple]) -> None:
    if len(sqlite_rows) != len(duckdb_rows):
        raise AssertionError(
            f"Different result lengths: {len(sqlite_rows)} and {len(duckdb_rows)}"
        )
    for row_number, (sqlite_row, duckdb_row) in enumerate(
        zip(sqlite_rows, duckdb_rows), start=1
    ):
        if len(sqlite_row) != len(duckdb_row):
            raise AssertionError(
                f"Different result shapes at row {row_number}: "
                f"{sqlite_row!r} != {duckdb_row!r}"
            )
        for sqlite_value, duckdb_value in zip(sqlite_row, duckdb_row):
            if isinstance(sqlite_value, (int, float)) and isinstance(
                duckdb_value, (int, float)
            ):
                if not math.isclose(
                    sqlite_value, duckdb_value, rel_tol=1e-12, abs_tol=0.01
                ):
                    raise AssertionError(
                        f"Result mismatch at row {row_number}: "
                        f"{sqlite_row!r} != {duckdb_row!r}"
                    )
            elif sqlite_value != duckdb_value:
                raise AssertionError(
                    f"Result mismatch at row {row_number}: "
                    f"{sqlite_row!r} != {duckdb_row!r}"
                )


def spread(times: list[float]) -> str:
    return f"{min(times):.1f}-{max(times):.1f}"


def main() -> None:
    if not HISTORY_DB.exists() or not PARQUET.exists():
        raise SystemExit("Run prepare.py and to_parquet.py first.")

    parquet_sql = PARQUET.resolve().as_posix().replace("'", "''")
    sqlite_connection = sqlite3.connect(HISTORY_DB)
    duckdb_connection = duckdb.connect(":memory:")
    try:
        history_rows = sqlite_connection.execute(
            "SELECT COUNT(*) FROM report_history"
        ).fetchone()[0]
        parquet_rows = duckdb_connection.execute(
            f"SELECT COUNT(*) FROM read_parquet('{parquet_sql}')"
        ).fetchone()[0]
        if history_rows != parquet_rows:
            raise AssertionError(
                f"Row-count mismatch: SQLite={history_rows}, Parquet={parquet_rows}"
            )
        print(f"Verified rows in both engines: {history_rows:,}")

        query_specs = (
            ("dashboard", DASHBOARD, DASHBOARD),
            ("monthly", MONTHLY_SQLITE, MONTHLY_DUCKDB),
        )
        for name, sqlite_template, duckdb_template in query_specs:
            sqlite_sql = sqlite_template.format(source="report_history")
            parquet_source = f"read_parquet('{parquet_sql}')"
            duckdb_sql = duckdb_template.format(source=parquet_source)
            sqlite_query = lambda query=sqlite_sql: sqlite_connection.execute(
                query
            ).fetchall()
            duckdb_query = lambda query=duckdb_sql: duckdb_connection.execute(
                query
            ).fetchall()

            expected = sqlite_query()
            actual = duckdb_query()
            assert_equal(expected, actual)

            sqlite_times = []
            duckdb_times = []
            for _ in range(RUNS):
                sqlite_times.append(timed_ms(sqlite_query))
                duckdb_times.append(timed_ms(duckdb_query))

            sqlite_median = statistics.median(sqlite_times)
            duckdb_median = statistics.median(duckdb_times)
            print(
                f"{name}: matching_groups={len(expected)} "
                f"sqlite_median_ms={sqlite_median:.1f} "
                f"sqlite_spread_ms={spread(sqlite_times)} "
                f"duckdb_median_ms={duckdb_median:.1f} "
                f"duckdb_spread_ms={spread(duckdb_times)} "
                f"sqlite_over_duckdb={sqlite_median / duckdb_median:.1f}x"
            )
    finally:
        sqlite_connection.close()
        duckdb_connection.close()


if __name__ == "__main__":
    main()
