# Module 3 SQL notes

## References consulted

- SQLite, [EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html).
- SQLite, [Query planner](https://www.sqlite.org/queryplanner.html).
- Python, [`sqlite3` parameter substitution](https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries).
- OWASP, [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html).
- [Relational algebra](https://en.wikipedia.org/wiki/Relational_algebra), for operator notation and SQL mapping.

## Concepts checked against the lab

- `SCAN` means the planner visits all rows (or all entries of an index). It is not automatically wrong for a small table or an aggregate.
- `SEARCH` indicates a constrained lookup. `USING INDEX` can require table-row lookups; `USING COVERING INDEX` means all requested columns are present in the index.
- `USE TEMP B-TREE` identifies sorting/grouping work not supplied by an access path.
- A normal B-tree does not efficiently seek a prefix for `LIKE '%ei%'`, because the pattern begins with a wildcard. Applying a function such as `lower(technician)` also prevents use of the plain `technician` index unless a matching expression index exists.
- SQL's logical evaluation order begins with `FROM`, then `WHERE`, grouping/`HAVING`, projection, and ordering. An aggregate alias is not available in `WHERE`; `SELECT customer_id, COUNT(*) AS order_count FROM orders WHERE order_count > 1 GROUP BY customer_id` fails, while `SELECT customer_id, COUNT(*) AS order_count FROM orders GROUP BY customer_id HAVING COUNT(*) > 1` is the correct aggregate filter.
- Relational algebra → SQL: selection `σ` → `WHERE`; projection `π` → `SELECT`; join `⋈` → `JOIN ... ON`; grouping `γ` → `GROUP BY` and aggregates; union/difference → `UNION`/`EXCEPT`; rename `ρ` → aliases.

## Task A — predictions and observed plans

Predictions before running the plan:

| Query | Prediction before index | Observed |
|---|---|---|
| `maint_job.technician = 'Beier'` | `SCAN maint_job` | Full scan before index; indexed search after `ix_job_tech` |
| `machine.machine_name = 'cnc-02'` | `SCAN machine` | Scan both before and after; no machine-name index |
| `technician LIKE '%ei%'` | `SCAN maint_job` | Scan before and after; leading wildcard cannot seek |
| `lower(technician) = 'beier'` | `SCAN maint_job` | Scan with the plain technician index |

The full CLI output, including the SQLite version and plan details, is in [`legacy-plan-output.txt`](legacy-plan-output.txt). `legacy-plan.sql` removes its test index at the end so replay does not leave benchmark state in the Module 2 database.

## Task 1 — AI candidate and verification

Prompt used: “SQLite schema: `customer(customer_id, name, city)`, `product(product_id, sku, price)`, `orders(order_id, customer_id, ordered_on, status)`, `order_line(order_id, product_id, qty)`. Write a query that returns, for each city, the number of distinct customers and the total revenue (`SUM(qty*price)`) of orders placed in 2025, ordered by revenue descending.”

The AI-assisted candidate is recorded in [`README.md`](README.md#task-1--ask-check-and-profile). It runs against the generated schema. The half-open date range is correct for the full calendar year; distinct customer counting avoids join fan-out; and revenue is line quantity times product price. The inner join defines the report as cities with qualifying orders, not every city regardless of activity. Raw plan evidence is in [`profile-results.md`](profile-results.md).

## Task 2 — benchmark result interpretation

The reproducible run is in [`benchmark-results.md`](benchmark-results.md). The plan is primary evidence of access-path changes; the time medians are machine- and cache-dependent. The date index is a clear win for a single-day date lookup. The product index helps a direct product filter but need not help the dashboard, which reaches `product` by its primary key. Wrapping the date column with `date()` prevents use of the ordinary date index.

## Task 3 — injection answer

Manually deleting apostrophes is not a general defense: input may occur in different SQL contexts, encodings and data types have edge cases, and identifiers cannot be handled like values. Parameter binding delegates quoting and value handling to the driver and prevents the input from becoming SQL syntax. See the executable [`injection_demo.py`](injection_demo.py).

## Task 4 — relational algebra check

For the city report:

```text
γ city; COUNT_DISTINCT(customer_id) → customers,
  SUM(qty × price) → revenue
(
  σ ordered_on >= '2025-01-01' ∧ ordered_on < '2026-01-01'
  (customer ⋈ orders ⋈ order_line ⋈ product)
)
```

The join predicates are the matching customer, order, and product IDs shown in the SQL. The date selection precedes grouping; the grouping emits one row per city.

## Curiosities collected

- The CTE manufactures rows from `1` to `240000`; there is no source table.
- Date filtering with `date(ordered_on)` changes the plan even though the comparison looks semantically equivalent.
- An index can alter the plan without improving a broad aggregation; the index's value depends on the query and selectivity.
- The synthetic customer/order modulo pattern means only 400 customers receive late orders. The grouped, correlated, and window queries should all omit the other customers to match the reference.
- A covering index is not simply “a faster index”; coverage depends on the columns requested by that particular query.

Sources for the curiosities are the corresponding queries and plans under `Module03/` and the official references above. This is a technical collection prepared from the runnable exercise, not a record of a peer exchange.

## Pod and sharing record

**Not yet completed:** add names, actual six-minute update notes, neighbouring-pod SQLite version and comparison, exchanged curiosities, and any course-channel post only after those activities take place. No pod or Discord activity is asserted by this starter evidence.
