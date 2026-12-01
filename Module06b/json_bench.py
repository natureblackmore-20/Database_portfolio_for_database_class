"""Demonstrate SQLite JSON queries and expression-index matching."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path


DB = Path(__file__).with_name("polyglot.db")


def main() -> None:
    rows = [
        ("cnc-01", '{"vendor":"Siemens","firmware":"4.2","calibrated":"2026-01-10"}'),
        ("cnc-02", '{"vendor":"Fanuc","firmware":"3.9"}'),
        (
            "molder-07",
            '{"vendor":"Arburg","firmware":"8.1","calibrated":"2025-11-02",'
            '"nozzle_mm":2.5}',
        ),
    ]
    for index in range(4, 1001):
        metadata = json.dumps(
            {
                "vendor": ("Siemens", "Fanuc", "Arburg")[index % 3],
                "firmware": f"{index % 5}.{index % 10}",
            }
        )
        rows.append((f"device-{index:04d}", metadata))

    with closing(sqlite3.connect(DB)) as connection:
        connection.executescript(
            """
            DROP TABLE IF EXISTS device;
            CREATE TABLE device(
                device_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                meta TEXT NOT NULL CHECK (json_valid(meta))
            ) STRICT;
            """
        )
        connection.executemany(
            "INSERT INTO device(name, meta) VALUES (?, ?)",
            rows,
        )
        connection.commit()

        print("-- JSON path as a scalar (first five rows)")
        for row in connection.execute(
            "SELECT name, json_extract(meta, '$.vendor') "
            "FROM device ORDER BY device_id LIMIT 5"
        ):
            print(row)

        print("-- ->> shorthand as a scalar (first five rows)")
        for row in connection.execute(
            "SELECT name, meta ->> '$.firmware' "
            "FROM device ORDER BY device_id LIMIT 5"
        ):
            print(row)

        print("-- json_each expands an object to rows")
        for row in connection.execute(
            "SELECT d.name, j.key, j.value "
            "FROM device AS d, json_each(d.meta) AS j "
            "WHERE d.name = 'cnc-01' ORDER BY j.key"
        ):
            print(row)

        connection.execute(
            "CREATE INDEX ix_device_vendor "
            "ON device(json_extract(meta, '$.vendor'))"
        )
        connection.commit()
        indexed_query = (
            "SELECT name FROM device "
            "WHERE json_extract(meta, '$.vendor') = 'Fanuc'"
        )
        shorthand_query = (
            "SELECT name FROM device WHERE meta ->> 'vendor' = 'Fanuc'"
        )
        indexed_plan = connection.execute(
            f"EXPLAIN QUERY PLAN {indexed_query}"
        ).fetchall()
        shorthand_plan = connection.execute(
            f"EXPLAIN QUERY PLAN {shorthand_query}"
        ).fetchall()
        indexed_count = connection.execute(
            "SELECT COUNT(*) FROM device "
            "WHERE json_extract(meta, '$.vendor') = 'Fanuc'"
        ).fetchone()[0]
        shorthand_count = connection.execute(
            "SELECT COUNT(*) FROM device WHERE meta ->> 'vendor' = 'Fanuc'"
        ).fetchone()[0]
        if indexed_count != shorthand_count:
            raise RuntimeError("The two JSON expressions returned different results")

        print("-- expression-index plan")
        print(indexed_plan)
        print("-- ->> plan")
        print(shorthand_plan)
        print(f"matching Fanuc rows: {indexed_count}")

        if "ix_device_vendor" not in str(indexed_plan):
            raise RuntimeError("SQLite did not use the vendor expression index")
        if "SCAN device" not in str(shorthand_plan):
            raise RuntimeError("Expected the different ->> expression to scan")

        print(f"verified devices: {len(rows)}")


if __name__ == "__main__":
    main()
