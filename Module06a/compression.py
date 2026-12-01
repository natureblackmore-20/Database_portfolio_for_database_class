"""Compare Snappy and Zstandard Parquet size and dashboard-query time."""

import os
import argparse
from pathlib import Path
import statistics
import tempfile
import time

import duckdb


HERE = Path(__file__).parent
SOURCE = HERE / "report_history.parquet"
OUTPUT = HERE / "report_zstd.parquet"


def sql_path(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "''")


def summary(connection: duckdb.DuckDBPyConnection, path: Path) -> tuple[int, float]:
    return connection.execute(
        f"""
        SELECT COUNT(*), ROUND(SUM(part_price), 2)
        FROM read_parquet('{sql_path(path)}')
        """
    ).fetchone()


def dashboard_ms(connection: duckdb.DuckDBPyConnection, path: Path) -> float:
    started = time.perf_counter()
    connection.execute(
        f"""
        SELECT machine_id, site, technician, ROUND(SUM(part_price), 2)
        FROM read_parquet('{sql_path(path)}')
        GROUP BY machine_id, site, technician
        """
    ).fetchall()
    return (time.perf_counter() - started) * 1000


def compression(connection: duckdb.DuckDBPyConnection, path: Path) -> list[str]:
    return [
        row[0]
        for row in connection.execute(
            f"""
            SELECT DISTINCT compression
            FROM parquet_metadata('{sql_path(path)}')
            WHERE path_in_schema = 'part_price'
            """
        ).fetchall()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace report_zstd.parquet")
    args = parser.parse_args()
    if not SOURCE.exists():
        raise SystemExit("Run to_parquet.py first.")

    connection = duckdb.connect(":memory:")
    try:
        if not OUTPUT.exists() or args.force:
            with tempfile.TemporaryDirectory(
                prefix="module06a-zstd-", dir=HERE
            ) as temporary:
                staged = Path(temporary) / "report_zstd.parquet"
                connection.execute(
                    f"""
                    COPY (SELECT * FROM read_parquet('{sql_path(SOURCE)}'))
                    TO '{sql_path(staged)}'
                    (FORMAT PARQUET, COMPRESSION ZSTD)
                    """
                )
                if summary(connection, staged) != summary(connection, SOURCE):
                    raise RuntimeError("Zstandard Parquet differs from source data")
                os.replace(staged, OUTPUT)
        elif (
            summary(connection, OUTPUT) != summary(connection, SOURCE)
            or not any(codec.upper() == "ZSTD" for codec in compression(connection, OUTPUT))
        ):
            raise SystemExit(
                "Existing report_zstd.parquet differs or is not Zstandard-compressed."
            )

        dashboard_ms(connection, SOURCE)
        dashboard_ms(connection, OUTPUT)
        source_times = []
        zstd_times = []
        for _ in range(3):
            source_times.append(dashboard_ms(connection, SOURCE))
            zstd_times.append(dashboard_ms(connection, OUTPUT))
        print(f"snappy_bytes={SOURCE.stat().st_size}")
        print(f"zstd_bytes={OUTPUT.stat().st_size}")
        print(f"source_codec={compression(connection, SOURCE)}")
        print(f"zstd_codec={compression(connection, OUTPUT)}")
        print(
            f"dashboard_median_ms: snappy={statistics.median(source_times):.3f} "
            f"zstd={statistics.median(zstd_times):.3f}"
        )
    finally:
        connection.close()


if __name__ == "__main__":
    main()
