"""Rebuild and verify the analytical Parquet copy from history.db."""

import argparse
import csv
import os
from pathlib import Path
import sqlite3
import tempfile
import time

import duckdb


HERE = Path(__file__).parent
HISTORY_DB = HERE / "history.db"
PARQUET = HERE / "report_history.parquet"
COLUMNS = [
    "job_id",
    "machine_id",
    "site",
    "technician",
    "part_no",
    "part_price",
    "done_on",
]


def sqlite_summary() -> tuple[int, float]:
    uri = HISTORY_DB.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        rows, total = connection.execute(
            "SELECT COUNT(*), ROUND(SUM(part_price), 2) FROM report_history"
        ).fetchone()
    finally:
        connection.close()
    return rows, total


def export_history(path: Path) -> None:
    uri = HISTORY_DB.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        cursor = connection.execute(
            """
            SELECT job_id, machine_id, site, technician,
                   part_no, part_price, done_on
            FROM report_history
            """
        )
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(COLUMNS)
            while rows := cursor.fetchmany(20_000):
                writer.writerows(rows)
    finally:
        connection.close()


def parquet_summary(connection: duckdb.DuckDBPyConnection, path: Path) -> tuple[int, float]:
    path_sql = path.resolve().as_posix().replace("'", "''")
    return connection.execute(
        f"""
        SELECT COUNT(*), ROUND(SUM(part_price), 2)
        FROM read_parquet('{path_sql}')
        """
    ).fetchone()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="report row-count and SUM(part_price) parity; exit 1 if they differ",
    )
    args = parser.parse_args()
    if not HISTORY_DB.exists():
        raise SystemExit("Run prepare.py first to create history.db.")

    started = time.perf_counter()
    sqlite_rows, sqlite_sum = sqlite_summary()
    with tempfile.TemporaryDirectory(
        prefix="module06a-refresh-", dir=HERE
    ) as temporary:
        temporary_dir = Path(temporary)
        csv_path = temporary_dir / "history.csv"
        parquet_path = temporary_dir / "report_history.parquet"
        export_history(csv_path)

        csv_sql = csv_path.as_posix().replace("'", "''")
        parquet_sql = parquet_path.as_posix().replace("'", "''")
        connection = duckdb.connect(":memory:")
        try:
            connection.execute(
                f"""
                COPY (
                    SELECT * FROM read_csv_auto(
                        '{csv_sql}', header = true, encoding = 'utf-8'
                    )
                )
                TO '{parquet_sql}' (FORMAT PARQUET, COMPRESSION SNAPPY)
                """
            )
            parquet_rows, parquet_sum = parquet_summary(connection, parquet_path)
        finally:
            connection.close()

        matches = (
            sqlite_rows == parquet_rows
            and round(sqlite_sum, 2) == round(parquet_sum, 2)
        )
        parquet_bytes = parquet_path.stat().st_size
        if matches:
            os.replace(parquet_path, PARQUET)

    elapsed_ms = (time.perf_counter() - started) * 1000
    check = "ok" if matches else "mismatch"
    print(
        f"sqlite_rows={sqlite_rows} parquet_rows={parquet_rows} "
        f"sqlite_checksum={sqlite_sum:.2f} parquet_checksum={parquet_sum:.2f} "
        f"parquet_bytes={parquet_bytes} elapsed_ms={elapsed_ms:.1f} "
        f"check={check}"
    )
    if not matches:
        return 1
    if args.check and not PARQUET.exists():
        raise RuntimeError("The verified Parquet output was not published.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
