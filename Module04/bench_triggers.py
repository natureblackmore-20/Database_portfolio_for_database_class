"""Measure 10,000 edge inserts with and without the vibration alarm trigger."""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median
from time import perf_counter


MODULE_DIR = Path(__file__).parent
SETUP_SQL = MODULE_DIR / "setup.sql"
TRIGGERS_SQL = MODULE_DIR / "triggers.sql"
ROWS_PER_RUN = 10_000
BASE_TS = datetime(2026, 4, 1)


def insert_batch(connection: sqlite3.Connection, with_trigger: bool) -> tuple[float, int]:
    connection.execute("DROP TRIGGER IF EXISTS trg_vib_alarm")
    if with_trigger:
        connection.executescript(TRIGGERS_SQL.read_text(encoding="utf-8"))
    connection.execute("DELETE FROM reading")
    connection.execute("DELETE FROM alarm")
    connection.execute("DELETE FROM audit")
    connection.commit()

    rows = [
        (
            2,
            (BASE_TS + timedelta(seconds=index)).strftime("%Y-%m-%d %H:%M:%S"),
            2.7,
            1,
        )
        for index in range(ROWS_PER_RUN)
    ]
    started = perf_counter()
    connection.executemany(
        "INSERT INTO reading(sensor_id, ts, value, interval_s) VALUES (?, ?, ?, ?)",
        rows,
    )
    connection.commit()
    elapsed_ms = (perf_counter() - started) * 1000
    alarm_count = connection.execute("SELECT COUNT(*) FROM alarm").fetchone()[0]
    return elapsed_ms, alarm_count


def main() -> None:
    connection = sqlite3.connect(":memory:")
    connection.executescript(SETUP_SQL.read_text(encoding="utf-8"))
    connection.executescript(TRIGGERS_SQL.read_text(encoding="utf-8"))

    timings = {"without": [], "with": []}
    alarm_counts = {"without": [], "with": []}
    for _ in range(3):
        elapsed, count = insert_batch(connection, with_trigger=False)
        timings["without"].append(elapsed)
        alarm_counts["without"].append(count)
        elapsed, count = insert_batch(connection, with_trigger=True)
        timings["with"].append(elapsed)
        alarm_counts["with"].append(count)

    print(f"SQLite runtime: {sqlite3.sqlite_version}")
    for label in ("without", "with"):
        print(
            f"Alarm trigger {label}: median={median(timings[label]):.3f} ms "
            f"runs_ms={[round(value, 3) for value in timings[label]]} "
            f"alarms={alarm_counts[label]}"
        )
    overhead = (median(timings["with"]) / median(timings["without"]) - 1) * 100
    print(f"Measured trigger overhead: {overhead:.1f}%")
    connection.close()


if __name__ == "__main__":
    main()
