"""Show SQLite's two-connection write-lock behavior as the server fallback."""

import sqlite3
import tempfile
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="module06b-lock-") as directory:
        database_path = Path(directory) / "shared.db"
        first = sqlite3.connect(database_path, timeout=1.0, isolation_level=None)
        second = sqlite3.connect(database_path, timeout=0.1, isolation_level=None)
        try:
            first.execute(
                "CREATE TABLE machine("
                "machine_id INTEGER PRIMARY KEY, parts_produced INTEGER NOT NULL)"
            )
            first.execute("INSERT INTO machine VALUES (1, 0)")

            first.execute("BEGIN IMMEDIATE")
            first.execute(
                "UPDATE machine SET parts_produced = parts_produced + 1 "
                "WHERE machine_id = 1"
            )
            print("writer 1: transaction open after updating machine 1")
            try:
                second.execute(
                    "UPDATE machine SET parts_produced = parts_produced + 1 "
                    "WHERE machine_id = 1"
                )
            except sqlite3.OperationalError as error:
                if "locked" not in str(error).lower():
                    raise
                print(f"writer 2 while writer 1 holds the lock: {error}")
            else:
                raise RuntimeError("Expected the second writer to be blocked")

            first.commit()
            print("writer 1: committed")

            second.execute(
                "UPDATE machine SET parts_produced = parts_produced + 1 "
                "WHERE machine_id = 1"
            )
            second.commit()
            result = first.execute(
                "SELECT parts_produced FROM machine WHERE machine_id = 1"
            ).fetchone()[0]
            if result != 2:
                raise RuntimeError(f"Expected two committed increments, got {result}")
            print(f"writer 2 after writer 1 commits: succeeded; final value={result}")
        finally:
            first.close()
            second.close()


if __name__ == "__main__":
    main()
