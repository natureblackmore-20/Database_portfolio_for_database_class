"""Profile the warehouse report before and after one index at a time."""

from pathlib import Path
import sqlite3
from statistics import median
from time import perf_counter


DB = Path(__file__).with_name("warehouse.db")
DASHBOARD = """
SELECT c.city, COUNT(DISTINCT c.customer_id) AS customers,
       SUM(ol.qty * p.price) AS revenue
FROM customer AS c
JOIN orders AS o ON o.customer_id = c.customer_id
JOIN order_line AS ol ON ol.order_id = o.order_id
JOIN product AS p ON p.product_id = ol.product_id
WHERE o.ordered_on >= '2025-01-01' AND o.ordered_on < '2026-01-01'
GROUP BY c.city
ORDER BY revenue DESC
"""
SINGLE_DAY = """
SELECT o.order_id, o.ordered_on, c.name
FROM orders AS o
JOIN customer AS c ON c.customer_id = o.customer_id
WHERE o.ordered_on = '2026-02-14'
"""
INDEXES = (
    ("ix_orders_ordered_on", "CREATE INDEX ix_orders_ordered_on ON orders(ordered_on)"),
    ("ix_orderline_order", "CREATE INDEX ix_orderline_order ON order_line(order_id)"),
    ("ix_orderline_product", "CREATE INDEX ix_orderline_product ON order_line(product_id)"),
)


def plan(connection: sqlite3.Connection, query: str, parameters: tuple = ()) -> list[str]:
    return [
        row[3]
        for row in connection.execute("EXPLAIN QUERY PLAN " + query, parameters)
    ]


def time_query(
    connection: sqlite3.Connection, query: str, parameters: tuple = (), runs: int = 3
) -> list[float]:
    elapsed_ms = []
    for _ in range(runs):
        started = perf_counter()
        connection.execute(query, parameters).fetchall()
        elapsed_ms.append((perf_counter() - started) * 1000)
    return elapsed_ms


def time_amortized(
    connection: sqlite3.Connection,
    query: str,
    parameters: tuple = (),
    batches: int = 5,
    iterations: int = 500,
) -> list[float]:
    elapsed_ms_per_execution = []
    for _ in range(batches):
        started = perf_counter()
        for _ in range(iterations):
            connection.execute(query, parameters).fetchall()
        elapsed_ms_per_execution.append(
            (perf_counter() - started) * 1000 / iterations
        )
    return elapsed_ms_per_execution


def report_measurements(
    connection: sqlite3.Connection, title: str, query: str
) -> None:
    timings = time_query(connection, query)
    print(f"{title} (3 runs, median {median(timings):.3f} ms)")
    print("  runs_ms:", ", ".join(f"{value:.3f}" for value in timings))
    for line in plan(connection, query):
        print("  plan:", line)


def main() -> None:
    if not DB.exists():
        raise SystemExit(f"{DB} not found; run Module03/setup.sql first")

    with sqlite3.connect(DB) as connection:
        for name, _ in INDEXES:
            connection.execute(f"DROP INDEX IF EXISTS {name}")
        connection.execute("DROP INDEX IF EXISTS ix_orders_customer_status")

        print(f"SQLite runtime: {sqlite3.sqlite_version}")
        report_measurements(connection, "Dashboard without indexes", DASHBOARD)

        before = time_amortized(connection, SINGLE_DAY)
        print(
            "Single-day lookup before date index "
            f"(5 batches x 500; median {median(before):.4f} ms/execution)"
        )
        print("  batch_ms:", ", ".join(f"{value:.4f}" for value in before))
        for line in plan(connection, SINGLE_DAY):
            print("  plan:", line)

        for name, statement in INDEXES:
            connection.execute(statement)
            report_measurements(connection, f"Dashboard with {name}", DASHBOARD)

            if name == "ix_orders_ordered_on":
                after = time_amortized(connection, SINGLE_DAY)
                print(
                    "Single-day lookup after date index "
                    f"(5 batches x 500; median {median(after):.4f} ms/execution)"
                )
                print("  batch_ms:", ", ".join(f"{value:.4f}" for value in after))
                for line in plan(connection, SINGLE_DAY):
                    print("  plan:", line)

        product_filter = (
            "SELECT COUNT(*) FROM order_line WHERE product_id = ?",
            (17,),
        )
        print("Product-filter query with ix_orderline_product")
        for line in plan(connection, *product_filter):
            print("  plan:", line)

        wrapped_date = """
        SELECT order_id FROM orders WHERE date(ordered_on) = '2026-02-14'
        """
        print("Function-wrapped date with ix_orders_ordered_on")
        for line in plan(connection, wrapped_date):
            print("  plan:", line)

        for name, _ in INDEXES:
            connection.execute(f"DROP INDEX IF EXISTS {name}")


if __name__ == "__main__":
    main()
