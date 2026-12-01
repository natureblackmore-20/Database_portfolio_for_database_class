# Task 5 — Window and subquery checks

The grouped reference, correlated subquery, and window-function query in [`window-rewrites.sql`](window-rewrites.sql) returned identical results: 400 customer/count rows. The first row is `(1, Customer 1, 30)` and the last is `(1996, Customer 1996, 30)`. The other 1,600 customers have no late orders and are excluded, matching the original grouped report.

SQLite runtime: 3.50.4. The file creates `ix_orders_customer_status(customer_id, status)` before running the comparisons.

## Plans

Grouped reference:

```text
SCAN o USING COVERING INDEX ix_orders_customer_status
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR GROUP BY
USE TEMP B-TREE FOR ORDER BY
```

Correlated subquery:

```text
SCAN c
CORRELATED SCALAR SUBQUERY
SEARCH o USING COVERING INDEX ix_orders_customer_status (customer_id=? AND status=?)
CORRELATED SCALAR SUBQUERY
SEARCH o USING COVERING INDEX ix_orders_customer_status (customer_id=? AND status=?)
USE TEMP B-TREE FOR ORDER BY
```

The correlated form executes indexed probes for each customer (one for the count and one for `EXISTS`). The index is important: without it, the scalar count could repeatedly scan the orders table.

Window function:

```text
CO-ROUTINE (subquery)
SCAN o USING COVERING INDEX ix_orders_customer_status
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
USE TEMP B-TREE FOR ORDER BY
USE TEMP B-TREE FOR DISTINCT
```

The window form scans late-order entries in customer order, then removes duplicate rows to leave one result per customer. Grouping is the most direct expression of the report; the correlated version reads like a per-customer lookup; the window version makes the per-customer count explicit while preserving detail rows until `DISTINCT`.
