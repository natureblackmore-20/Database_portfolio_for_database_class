"""Reproduce the update, insert, and delete anomalies in the five-row relation."""

import sqlite3


SAMPLE_ROWS = (
    (1, "cnc-01", "Gütersloh", "tech-0", "P-0001", 6.00),
    (1, "cnc-01", "Gütersloh", "tech-0", "P-0002", 7.00),
    (2, "cnc-02", "Gütersloh", "tech-1", "P-0001", 6.00),
    (2, "cnc-02", "Gütersloh", "tech-1", "P-0003", 8.50),
    (3, "cnc-01", "Gütersloh", "tech-0", "P-0003", 8.50),
)


def main() -> None:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        """
        CREATE TABLE flat5(
            job_id INTEGER, machine_id TEXT, site TEXT,
            technician TEXT, part_no TEXT, part_price REAL
        )
        """
    )
    connection.executemany("INSERT INTO flat5 VALUES (?, ?, ?, ?, ?, ?)", SAMPLE_ROWS)

    cursor = connection.execute(
        "UPDATE flat5 SET site = 'Bielefeld' "
        "WHERE machine_id = 'cnc-01' AND job_id = 1 AND part_no = 'P-0001'"
    )
    print(f"Update anomaly: changed rows={cursor.rowcount}")
    sites = connection.execute(
        "SELECT DISTINCT site FROM flat5 WHERE machine_id = 'cnc-01'"
    ).fetchall()
    escaped_sites = sorted(site.encode("unicode_escape").decode("ascii") for (site,) in sites)
    print(
        "Conflicting site values for one machine after a partial update:",
        escaped_sites,
    )

    connection.execute(
        "INSERT INTO flat5 VALUES (NULL, NULL, NULL, NULL, 'P-0099', 12.00)"
    )
    print(
        "Unconstrained insert of a part without a job:",
        connection.execute(
            "SELECT job_id, part_no, part_price FROM flat5 WHERE part_no = 'P-0099'"
        ).fetchone(),
        "(accepted by the loose DDL, but it is not a valid job-part fact)",
    )
    connection.execute(
        """
        CREATE TABLE part_catalog(
            part_no TEXT PRIMARY KEY,
            part_price REAL NOT NULL
        )
        """
    )
    connection.execute(
        "INSERT INTO part_catalog VALUES ('P-0099', 12.00)"
    )
    print(
        "Normalized part-only insert:",
        connection.execute("SELECT * FROM part_catalog").fetchall(),
    )

    cursor = connection.execute(
        "DELETE FROM flat5 WHERE job_id = 1 AND part_no = 'P-0002'"
    )
    remaining = connection.execute(
        "SELECT COUNT(*) FROM flat5 WHERE part_no = 'P-0002'"
    ).fetchone()[0]
    print(
        f"Delete anomaly: deleted rows={cursor.rowcount}; "
        f"remaining P-0002 facts={remaining} (its 7.00 price is lost)",
    )
    connection.close()


if __name__ == "__main__":
    main()
