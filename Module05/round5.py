"""Measure duplicate-fact update counts and object storage with dbstat."""

from pathlib import Path
import sqlite3
import subprocess


DB = Path(__file__).with_name("studio.db")


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run setup.sql and report.sql first")

    with sqlite3.connect(DB) as connection:
        normalized = connection.execute(
            "UPDATE machine SET site = 'Bielefeld' "
            "WHERE machine_id = 'cnc-02'"
        )
        normalized_rows = normalized.rowcount
        connection.commit()
        report = connection.execute(
            "UPDATE report_jobpart SET site = 'Bielefeld' "
            "WHERE machine_id = 'cnc-02'"
        )
        report_rows = report.rowcount
        connection.commit()

    storage = subprocess.run(
        [
            "sqlite3",
            "-noheader",
            "-separator",
            "|",
            str(DB),
            "SELECT name, SUM(pgsize) FROM dbstat GROUP BY name ORDER BY name;",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    names = {
        name: int(size)
        for name, size in (line.split("|", 1) for line in storage.stdout.splitlines())
    }
    normalized_tables = sum(
        names.get(name, 0) for name in ("job", "job_part", "part", "machine")
    )
    normalized_indexes = sum(
        size
        for name, size in names.items()
        if name
        in {
            "sqlite_autoindex_job_part_1",
            "sqlite_autoindex_part_1",
            "sqlite_autoindex_machine_1",
        }
    )
    report_table = names.get("report_jobpart", 0)
    report_index = names.get("ix_report_machine", 0)
    flat_table = names.get("flat_jobpart", 0)
    flat_index = names.get("ix_flat_machine", 0)
    print(f"Normalized site rows touched: {normalized_rows}")
    print(f"Denormalized report rows touched: {report_rows}")
    print(f"Normalized tables bytes: {normalized_tables}")
    print(f"Normalized primary/unique index bytes: {normalized_indexes}")
    print(f"Normalized total bytes: {normalized_tables + normalized_indexes}")
    print(f"Report table bytes: {report_table}")
    print(f"Report index bytes: {report_index}")
    print(f"Report total bytes: {report_table + report_index}")
    print(f"Flat table bytes: {flat_table}")
    print(f"Flat index bytes: {flat_index}")
    print(f"Database file bytes: {DB.stat().st_size}")


if __name__ == "__main__":
    main()
