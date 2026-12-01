"""Compare the given dashboard session key-value access pattern."""

import dbm
import shelve
import sqlite3
import time
from contextlib import closing
from pathlib import Path


HERE = Path(__file__).resolve().parent
SHELF_PATH = HERE / "sessions"
SQLITE_PATH = HERE / "sessions.db"
N = 20_000


def session_key(index: int) -> str:
    return f"session-{index}"


def session_value(index: int) -> str:
    return f"user-{index % 100}:filter=city:{index % 4}"


def main() -> None:
    with shelve.open(str(SHELF_PATH)) as database:
        start = time.perf_counter()
        for index in range(N):
            database[session_key(index)] = session_value(index)
        shelf_set = time.perf_counter() - start

    with shelve.open(str(SHELF_PATH), flag="r") as database:
        start = time.perf_counter()
        for index in range(N):
            database[session_key(index)]
        shelf_get = time.perf_counter() - start

        # Confirm representative values without adding verification to the timing.
        if database[session_key(0)] != session_value(0):
            raise RuntimeError("Shelve returned an unexpected session value")
        if database[session_key(N - 1)] != session_value(N - 1):
            raise RuntimeError("Shelve returned an unexpected final session value")
        if len(database) != N:
            raise RuntimeError(f"Expected {N} shelf records, found {len(database)}")

    with closing(sqlite3.connect(SQLITE_PATH)) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS session("
            "k TEXT PRIMARY KEY, v TEXT NOT NULL)"
        )
        connection.execute("DELETE FROM session")
        start = time.perf_counter()
        cursor = connection.executemany(
            "INSERT OR REPLACE INTO session(k, v) VALUES (?, ?)",
            (
                (session_key(index), session_value(index))
                for index in range(N)
            ),
        )
        connection.commit()
        sqlite_set = time.perf_counter() - start
        if cursor.rowcount != N:
            raise RuntimeError(f"Expected {N} SQLite writes, got {cursor.rowcount}")

        start = time.perf_counter()
        for index in range(N):
            connection.execute(
                "SELECT v FROM session WHERE k = ?",
                (session_key(index),),
            ).fetchone()
        sqlite_get = time.perf_counter() - start

        count = connection.execute("SELECT COUNT(*) FROM session").fetchone()[0]
        first = connection.execute(
            "SELECT v FROM session WHERE k = ?", (session_key(0),)
        ).fetchone()[0]
        last = connection.execute(
            "SELECT v FROM session WHERE k = ?", (session_key(N - 1),)
        ).fetchone()[0]
        if count != N or first != session_value(0) or last != session_value(N - 1):
            raise RuntimeError("SQLite session verification failed")

    print(f"shelve backend={dbm.whichdb(str(SHELF_PATH))}")
    print(f"shelve set={shelf_set:8.3f}s get={shelf_get:8.3f}s")
    print(f"sqlite set={sqlite_set:8.3f}s get={sqlite_get:8.3f}s")
    print(f"verified records: shelve={N} sqlite={count}")


if __name__ == "__main__":
    main()
