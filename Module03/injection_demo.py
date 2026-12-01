"""Show why SQL values must be bound as parameters, using only the local lab DB."""

import sqlite3
from pathlib import Path


DB = Path(__file__).with_name("warehouse.db")


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run Module03/setup.sql first")

    with sqlite3.connect(DB) as connection:
        name = "Customer 1"
        vulnerable_sql = (
            f"SELECT customer_id, name FROM customer WHERE name = '{name}'"
        )
        print("normal:", connection.execute(vulnerable_sql).fetchall())

        payload = "' OR '1'='1"
        injected_sql = (
            f"SELECT customer_id, name FROM customer WHERE name = '{payload}'"
        )
        injected_rows = connection.execute(injected_sql).fetchall()
        print(f"injected: {injected_rows[:3]} ... ({len(injected_rows)} rows)")

        safe_sql = "SELECT customer_id, name FROM customer WHERE name = ?"
        print("safe:", connection.execute(safe_sql, (payload,)).fetchall())


if __name__ == "__main__":
    main()
