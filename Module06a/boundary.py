"""Compare repeated single-row writes with batched writes and point lookups."""

import statistics
import time

import duckdb
import sqlite3


N = 1_000
RUNS = 3
ROWS = [(i, f"k{i}", i * 1.5) for i in range(N)]


def run_case(engine: str, batched: bool) -> tuple[float, float]:
    if engine == "sqlite":
        connection = sqlite3.connect(":memory:")
        connection.execute(
            "CREATE TABLE s(id INTEGER PRIMARY KEY, k TEXT, v REAL)"
        )
    else:
        connection = duckdb.connect(":memory:")
        connection.execute(
            "CREATE TABLE s(id INTEGER PRIMARY KEY, k TEXT, v DOUBLE)"
        )

    started = time.perf_counter()
    if batched:
        connection.executemany("INSERT INTO s VALUES (?, ?, ?)", ROWS)
    else:
        for row in ROWS:
            connection.execute("INSERT INTO s VALUES (?, ?, ?)", row)
    if engine == "sqlite":
        connection.commit()
    insert_ms = (time.perf_counter() - started) * 1000

    started = time.perf_counter()
    values = [
        connection.execute("SELECT v FROM s WHERE id = ?", (i,)).fetchone()[0]
        for i in range(N)
    ]
    lookup_ms = (time.perf_counter() - started) * 1000

    row_count, total = connection.execute(
        "SELECT COUNT(*), SUM(v) FROM s"
    ).fetchone()
    if row_count != N or round(total, 2) != 749_250.0:
        raise AssertionError(f"{engine} write verification failed")
    if values != [row[2] for row in ROWS]:
        raise AssertionError(f"{engine} lookup verification failed")

    connection.close()
    return insert_ms, lookup_ms


def report(engine: str, batched: bool) -> None:
    samples = [run_case(engine, batched) for _ in range(RUNS)]
    inserts = [sample[0] for sample in samples]
    lookups = [sample[1] for sample in samples]
    label = "executemany" if batched else "single statements"
    print(
        f"{engine} {label}: "
        f"insert_median_ms={statistics.median(inserts):.1f} "
        f"insert_spread_ms={min(inserts):.1f}-{max(inserts):.1f} "
        f"lookup_median_ms={statistics.median(lookups):.1f} "
        f"lookup_spread_ms={min(lookups):.1f}-{max(lookups):.1f}"
    )


if __name__ == "__main__":
    for engine_name in ("sqlite", "duckdb"):
        for use_batch in (False, True):
            report(engine_name, use_batch)
