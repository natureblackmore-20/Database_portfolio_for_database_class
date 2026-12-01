"""Write a date-sorted Parquet copy and inspect row-group pruning statistics."""

import argparse
import os
from pathlib import Path
import tempfile
import time

import duckdb


HERE = Path(__file__).parent
SOURCE = HERE / "report_history.parquet"
OUTPUT = HERE / "sorted.parquet"


def sql_path(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "''")


def summary(connection: duckdb.DuckDBPyConnection, path: Path) -> tuple[int, float]:
    return connection.execute(
        f"""
        SELECT COUNT(*), ROUND(SUM(part_price), 2)
        FROM read_parquet('{sql_path(path)}')
        """
    ).fetchone()


def month_summary(
    connection: duckdb.DuckDBPyConnection, path: Path
) -> tuple[int, float]:
    return connection.execute(
        f"""
        SELECT COUNT(*), ROUND(SUM(part_price), 2)
        FROM read_parquet('{sql_path(path)}')
        WHERE done_on >= DATE '2026-02-01'
          AND done_on < DATE '2026-03-01'
        """
    ).fetchone()


def query_ms(connection: duckdb.DuckDBPyConnection, path: Path) -> float:
    started = time.perf_counter()
    month_summary(connection, path)
    return (time.perf_counter() - started) * 1000


def date_groups_are_sorted(connection: duckdb.DuckDBPyConnection, path: Path) -> bool:
    groups = connection.execute(
        f"""
        SELECT stats_min, stats_max
        FROM parquet_metadata('{sql_path(path)}')
        WHERE path_in_schema = 'done_on'
        ORDER BY row_group_id
        """
    ).fetchall()
    return all(
        previous_max <= current_min
        for (_, previous_max), (current_min, _) in zip(groups, groups[1:])
    )


def date_group_metadata(
    connection: duckdb.DuckDBPyConnection, path: Path
) -> list[tuple[int, str, str]]:
    return connection.execute(
        f"""
        SELECT row_group_id, stats_min, stats_max
        FROM parquet_metadata('{sql_path(path)}')
        WHERE path_in_schema = 'done_on'
        ORDER BY row_group_id
        LIMIT 5
        """
    ).fetchall()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace sorted.parquet")
    args = parser.parse_args()
    if not SOURCE.exists():
        raise SystemExit("Run to_parquet.py first.")

    connection = duckdb.connect(":memory:")
    try:
        if not OUTPUT.exists() or args.force:
            with tempfile.TemporaryDirectory(
                prefix="module06a-sort-", dir=HERE
            ) as temporary:
                staged = Path(temporary) / "sorted.parquet"
                connection.execute(
                    f"""
                    COPY (
                        SELECT * FROM read_parquet('{sql_path(SOURCE)}')
                        ORDER BY done_on
                    )
                    TO '{sql_path(staged)}' (FORMAT PARQUET, COMPRESSION SNAPPY)
                    """
                )
                source_summary = summary(connection, SOURCE)
                sorted_summary = summary(connection, staged)
                if source_summary != sorted_summary:
                    raise RuntimeError(
                        f"Sorted Parquet mismatch: {source_summary} != {sorted_summary}"
                    )
                os.replace(staged, OUTPUT)
        elif (
            summary(connection, SOURCE) != summary(connection, OUTPUT)
            or not date_groups_are_sorted(connection, OUTPUT)
        ):
            raise SystemExit(
                "Existing sorted.parquet differs or is not date-sorted; "
                "rerun with --force."
            )

        print(f"source_bytes={SOURCE.stat().st_size}")
        print(f"sorted_bytes={OUTPUT.stat().st_size}")
        for label, path in (("unsorted", SOURCE), ("sorted", OUTPUT)):
            print(f"{label} first date row groups (row_group_id, min, max):")
            for row in date_group_metadata(connection, path):
                print(row)
            print(
                f"{label} row groups date-ordered: "
                f"{date_groups_are_sorted(connection, path)}"
            )

        source_month = month_summary(connection, SOURCE)
        sorted_month = month_summary(connection, OUTPUT)
        if source_month != sorted_month:
            raise RuntimeError(
                f"One-month query mismatch: {source_month} != {sorted_month}"
            )
        print(f"one_month_rows_sum={source_month}")
        query_ms(connection, SOURCE)
        query_ms(connection, OUTPUT)
        source_times = []
        sorted_times = []
        for _ in range(5):
            source_times.append(query_ms(connection, SOURCE))
            sorted_times.append(query_ms(connection, OUTPUT))
        print(
            "one-month warm medians_ms: "
            f"original={sorted(source_times)[len(source_times) // 2]:.3f} "
            f"sorted={sorted(sorted_times)[len(sorted_times) // 2]:.3f}"
        )
    finally:
        connection.close()


if __name__ == "__main__":
    main()
