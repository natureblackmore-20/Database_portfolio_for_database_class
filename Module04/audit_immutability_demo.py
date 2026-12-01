"""Verify that audit rows are append-only."""

import sqlite3
from pathlib import Path


DB = Path(__file__).with_name("edge.db")


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run setup.sql and triggers.sql first")

    with sqlite3.connect(DB) as connection:
        for label, statement in (
            ("UPDATE audit", "UPDATE audit SET new_value = 999 WHERE audit_id = 1"),
            ("DELETE audit", "DELETE FROM audit WHERE audit_id = 1"),
        ):
            try:
                connection.execute(statement)
            except sqlite3.IntegrityError as error:
                print(f"{label} rejected: {error}")
            else:
                raise AssertionError(f"{label} unexpectedly succeeded")


if __name__ == "__main__":
    main()
