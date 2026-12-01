"""Expand the UTF-8 Module 5 CSV into the analytical Parquet copy."""

import argparse
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile

import duckdb


HERE = Path(__file__).parent
CSV_PATH = HERE / "report_jobpart.csv"
HISTORY_DB = HERE / "history.db"
QUARTERS = 10


def sqlite_summary() -> tuple[int, float]:
    uri = HISTORY_DB.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        rows, total = connection.execute(
            "SELECT COUNT(*), ROUND(SUM(part_price), 2) FROM report_history"
        ).fetchone()
    return rows, total


def parquet_summary(path: Path) -> tuple[int, float]:
    path_sql = path.resolve().as_posix().replace("'", "''")
    connection = duckdb.connect(":memory:")
    try:
        rows, total = connection.execute(
            f"""
            SELECT COUNT(*), ROUND(SUM(part_price), 2)
            FROM read_parquet('{path_sql}')
            """
        ).fetchone()
    finally:
        connection.close()
    return rows, total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=HERE / "report_history.parquet",
        help="Parquet output path",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing Parquet output",
    )
    args = parser.parse_args()
    output = args.output.resolve()

    if not CSV_PATH.exists() or not HISTORY_DB.exists():
        raise SystemExit("Run prepare.py first to create the CSV and history database.")

    expected_rows, expected_sum = sqlite_summary()
    if output.exists() and not args.force:
        existing_rows, existing_sum = parquet_summary(output)
        if (
            existing_rows == expected_rows
            and round(existing_sum, 2) == round(expected_sum, 2)
        ):
            print(f"parquet rows: {existing_rows}")
            print(f"parquet checksum: {existing_sum:.2f}")
            print(f"parquet bytes: {output.stat().st_size}")
            print("existing output verified; not overwritten")
            return
        raise SystemExit(
            f"{output} exists but does not match history.db; rerun with --force."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    csv_sql = CSV_PATH.resolve().as_posix().replace("'", "''")
    with tempfile.TemporaryDirectory(
        prefix="module06a-parquet-", dir=output.parent
    ) as temporary:
        staged_output = Path(temporary) / "report_history.parquet"
        output_sql = staged_output.as_posix().replace("'", "''")
        connection = duckdb.connect(":memory:")
        try:
            connection.execute(
                f"""
                COPY (
                    SELECT r.job_id + q.k * 1000000 AS job_id,
                           r.machine_id, r.site, r.technician, r.part_no,
                           r.part_price,
                           CAST(r.done_on AS DATE)
                               + CAST(q.k * 91 AS INTEGER) AS done_on
                    FROM read_csv_auto(
                        '{csv_sql}', header = true, encoding = 'utf-8'
                    ) AS r
                    CROSS JOIN range(0, {QUARTERS}) AS q(k)
                )
                TO '{output_sql}' (FORMAT PARQUET, COMPRESSION SNAPPY)
                """
            )
            rows, total = connection.execute(
                f"""
                SELECT COUNT(*), ROUND(SUM(part_price), 2)
                FROM read_parquet('{output_sql}')
                """
            ).fetchone()
        finally:
            connection.close()

        if (
            rows != expected_rows
            or round(total, 2) != round(expected_sum, 2)
        ):
            raise RuntimeError(
                f"Parquet mismatch: rows={rows}/{expected_rows}, "
                f"sum={total}/{expected_sum}"
            )
        os.replace(staged_output, output)

    print(f"parquet rows: {rows}")
    print(f"parquet checksum: {total:.2f}")
    print(f"parquet bytes: {output.stat().st_size}")


if __name__ == "__main__":
    main()
