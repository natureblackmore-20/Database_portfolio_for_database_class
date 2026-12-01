"""Extend Module 5's report rows across ten 91-day quarters."""

import argparse
import csv
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile


HERE = Path(__file__).parent
SOURCE = HERE.parent / "Module05" / "normalize.db"
QUARTERS = 10
EXPECTED_COLUMNS = [
    "job_id",
    "machine_id",
    "site",
    "technician",
    "part_no",
    "part_price",
    "done_on",
]


def sqlite_summary(path: Path) -> tuple[int, float]:
    uri = path.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as connection:
        rows, total = connection.execute(
            "SELECT COUNT(*), ROUND(SUM(part_price), 2) FROM report_history"
        ).fetchone()
    return rows, total


def csv_summary(path: Path) -> tuple[list[str] | None, int, float]:
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        header = next(reader, None)
        rows = 0
        total = 0.0
        for row in reader:
            rows += 1
            total += float(row[5])
    return header, rows, round(total, 2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=HERE,
        help="directory for history.db and report_jobpart.csv",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="rebuild existing outputs after checking the source database",
    )
    args = parser.parse_args()

    if not SOURCE.exists():
        raise SystemExit(
            "Module05/normalize.db is missing; rebuild it with the Module 5 setup."
        )

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    history_db = output_dir / "history.db"
    csv_path = output_dir / "report_jobpart.csv"

    with closing(
        sqlite3.connect(SOURCE.resolve().as_uri() + "?mode=ro", uri=True)
    ) as source:
        source_rows, source_sum = source.execute(
            "SELECT COUNT(*), ROUND(SUM(part_price), 2) FROM report_jobpart"
        ).fetchone()
    if source_rows != 200_000:
        raise ValueError(f"Expected 200,000 source rows, found {source_rows}")

    if history_db.exists() or csv_path.exists():
        if not args.force and history_db.exists() and csv_path.exists():
            history_rows, history_sum = sqlite_summary(history_db)
            csv_header, csv_rows, csv_sum = csv_summary(csv_path)
            if (
                history_rows == source_rows * QUARTERS
                and round(history_sum, 2) == round(source_sum * QUARTERS, 2)
                and csv_header == EXPECTED_COLUMNS
                and csv_rows == source_rows
                and csv_sum == round(source_sum, 2)
            ):
                print(f"history rows: {history_rows}")
                print(f"history checksum: {history_sum:.2f}")
                print(f"csv bytes: {csv_path.stat().st_size}")
                print("existing outputs verified; not overwritten")
                return
        if not args.force:
            raise SystemExit(
                "Output files already exist and do not match the source. "
                "Move them aside or rerun with --force to rebuild."
            )

    with tempfile.TemporaryDirectory(
        prefix="module06a-build-", dir=output_dir
    ) as temporary:
        temporary_dir = Path(temporary)
        staged_db = temporary_dir / "history.db"
        staged_csv = temporary_dir / "report_jobpart.csv"
        source_uri = SOURCE.resolve().as_uri() + "?mode=ro"

        with closing(sqlite3.connect(staged_db, uri=True)) as connection:
            connection.execute("ATTACH DATABASE ? AS m5", (source_uri,))
            connection.execute(
                """
                CREATE TABLE report_history(
                    job_id INTEGER,
                    machine_id TEXT,
                    site TEXT,
                    technician TEXT,
                    part_no TEXT,
                    part_price REAL,
                    done_on TEXT
                )
                """
            )
            connection.execute(
                f"""
                INSERT INTO report_history
                SELECT r.job_id + q.k * 1000000, r.machine_id, r.site,
                       r.technician, r.part_no, r.part_price,
                       date(r.done_on, '+' || (q.k * 91) || ' days')
                FROM m5.report_jobpart AS r
                CROSS JOIN (
                    WITH RECURSIVE quarters(k) AS (
                        SELECT 0
                        UNION ALL
                        SELECT k + 1 FROM quarters WHERE k < {QUARTERS - 1}
                    )
                    SELECT k FROM quarters
                ) AS q
                """
            )
            history_rows, history_sum = connection.execute(
                "SELECT COUNT(*), ROUND(SUM(part_price), 2) FROM report_history"
            ).fetchone()
            connection.commit()

            with staged_csv.open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(EXPECTED_COLUMNS)
                writer.writerows(
                    connection.execute(
                        """
                        SELECT job_id, machine_id, site, technician,
                               part_no, part_price, done_on
                        FROM m5.report_jobpart
                        """
                    )
                )

        csv_header, csv_rows, csv_sum = csv_summary(staged_csv)
        if (
            history_rows != source_rows * QUARTERS
            or round(history_sum, 2) != round(source_sum * QUARTERS, 2)
            or csv_header != EXPECTED_COLUMNS
            or csv_rows != source_rows
            or csv_sum != round(source_sum, 2)
        ):
            raise RuntimeError("Generated outputs failed row-count or sum checks")

        os.replace(staged_db, history_db)
        os.replace(staged_csv, csv_path)

    print(f"history rows: {history_rows}")
    print(f"history checksum: {history_sum:.2f}")
    print(f"csv bytes: {csv_path.stat().st_size}")


if __name__ == "__main__":
    main()
