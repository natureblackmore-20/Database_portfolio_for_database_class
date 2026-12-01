"""Print DuckDB's measured physical plan for the all-history dashboard aggregate."""

from pathlib import Path

import duckdb


HERE = Path(__file__).parent
PARQUET = HERE / "report_history.parquet"


def main() -> None:
    if not PARQUET.exists():
        raise SystemExit("Run to_parquet.py first.")

    parquet_sql = PARQUET.resolve().as_posix().replace("'", "''")
    connection = duckdb.connect(":memory:")
    try:
        plan = connection.execute(
            f"""
            EXPLAIN ANALYZE
            SELECT machine_id, site, technician,
                   ROUND(SUM(part_price), 2) AS cost
            FROM read_parquet('{parquet_sql}')
            GROUP BY machine_id, site, technician
            """
        ).fetchone()[1]
    finally:
        connection.close()

    print(plan.encode("ascii", "backslashreplace").decode("ascii"))


if __name__ == "__main__":
    main()
