"""Demonstrate database read-only mode and connection-level query_only."""

import sqlite3
from pathlib import Path


DB = Path(__file__).with_name("edge.db")


def expect_read_only(connection: sqlite3.Connection, label: str) -> None:
    try:
        connection.execute("DELETE FROM reading WHERE reading_id = 1")
    except sqlite3.OperationalError as error:
        print(f"{label}: write rejected: {error}")
    else:
        raise AssertionError(f"{label} unexpectedly allowed a DELETE")


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run setup.sql and triggers.sql first")

    read_only_uri = DB.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(read_only_uri, uri=True)
    print(
        "mode=ro health rows:",
        connection.execute(
            "SELECT machine_id, metric, peak, n FROM machine_health "
            "ORDER BY machine_id, metric"
        ).fetchall(),
    )
    expect_read_only(connection, "URI mode=ro")
    connection.close()

    connection = sqlite3.connect(DB)
    connection.execute("PRAGMA query_only = ON")
    expect_read_only(connection, "PRAGMA query_only")
    connection.close()


if __name__ == "__main__":
    main()
