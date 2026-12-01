# Module 3 — LLM-Assisted SQL and Query Profiling

This module uses a reproducible SQLite warehouse to practise DQL, relational algebra, query-plan reading, index benchmarking, AI verification, and safe parameter binding.

## Table of Contents

- [Learning Goals](#learning-goals)
- [Study and pod work](#study-and-pod-work)
- [Task A — Plan safari](#task-a--plan-safari)
- [Task B — Algebra check](#task-b--algebra-check)
- [Task C — Explain and share](#task-c--explain-and-share)
- [Build the warehouse](#build-the-warehouse)
- [Task 1 — Ask, check, and profile](#task-1--ask-check-and-profile)
- [Task 2 — Index benchmark](#task-2--index-benchmark)
- [Task 3 — Injection drill](#task-3--injection-drill)
- [Task 4 — Algebra to plan](#task-4--algebra-to-plan)
- [Task 5 — Window and subquery rewrites](#task-5--window-and-subquery-rewrites)
- [Harvest and evidence](#harvest-and-evidence)
- [Reflection](#reflection)

## Learning Goals

1. Write DQL with joins, grouping, `HAVING`, subqueries, and window functions.
2. Read `EXPLAIN QUERY PLAN`, distinguishing scans, searches, and covering-index access.
3. Measure index effects, report plans alongside medians, and explain when an index is ignored.
4. Verify an AI-generated query for correctness, performance, and edge cases.
5. Demonstrate why bound parameters prevent SQL injection.

The runnable scripts and observed results below provide technical evidence for these goals. Actual pod discussions and personal reflections are identified separately rather than claimed as completed.

## Study and pod work

[`sql-notes.md`](sql-notes.md) collects references, verified concepts, the AI-query check, and technical curiosities. [`legacy-plan.sql`](legacy-plan.sql) and [`legacy-plan-output.txt`](legacy-plan-output.txt) preserve the Module 2 plan safari. The generated warehouse and benchmarks are reproducible from [`setup.sql`](setup.sql) and [`bench.py`](bench.py).

### Task A — Plan safari

Predictions and recorded SQLite CLI output are in [`sql-notes.md`](sql-notes.md) and [`legacy-plan-output.txt`](legacy-plan-output.txt). The equality lookup changes from a full scan to an index search when `ix_job_tech` exists. Machine lookup remains a scan because that column has no index; a leading-wildcard `LIKE` and a function-wrapped technician lookup also scan. The script drops its temporary index when done.

### Task B — Algebra check

The verified expression for the city revenue report is given under [Task 4](#task-4--algebra-to-plan) and in [`sql-notes.md`](sql-notes.md). It maps the date selection and joins to the grouped output in the runnable query.

### Task C — Explain and share

**Still personal:** compare these plans with a neighbouring pod, record the other pod's SQLite version and discussion, and share the agreed curiosities through the course channel. No peer discussion or Discord post is claimed here.

## Build the warehouse

Run from the repository root in PowerShell:

```powershell
sqlite3 Module03\warehouse.db ".read Module03/setup.sql"
sqlite3 Module03\warehouse.db "SELECT 'orders', COUNT(*) FROM orders UNION ALL SELECT 'lines', COUNT(*) FROM order_line;"
```

Expected counts are 60,000 orders and 240,000 order lines. `warehouse.db` is a generated local file and is ignored by Git. The script intentionally follows the starter schema without foreign keys; referential constraints are the subject of Module 4.

The setup uses a recursive CTE as a row generator, inserts using `INSERT ... SELECT`, derives customers with modulo arithmetic, builds date modifiers with string concatenation, and zero-pads SKUs using `printf`. For `x = 540`, `x % 540` is zero, so the resulting order date is `2025-01-01`.

## Task 1 — Ask, check, and profile

The prompt asks for distinct customers and line revenue per city, for orders placed in calendar year 2025. The checked candidate query is:

```sql
SELECT c.city, COUNT(DISTINCT c.customer_id) AS customers,
       SUM(ol.qty * p.price) AS revenue
FROM customer AS c
JOIN orders AS o ON o.customer_id = c.customer_id
JOIN order_line AS ol ON ol.order_id = o.order_id
JOIN product AS p ON p.product_id = ol.product_id
WHERE o.ordered_on >= '2025-01-01' AND o.ordered_on < '2026-01-01'
GROUP BY c.city
ORDER BY revenue DESC;
```

The half-open date interval includes all of 2025 and no dates in 2026. `COUNT(DISTINCT ...)` avoids multiplying customers by their orders and line items; revenue correctly sums each line's quantity times its product price. The inner joins report only cities having at least one qualifying order. If “each city” must include cities with no 2025 orders, use left joins and put the date condition in the `orders` join condition; use `COUNT(DISTINCT o.customer_id)` and `COALESCE(SUM(...), 0)`.

The replayable plan and result query is [`dashboard.sql`](dashboard.sql). Saved evidence, including each `SCAN` and temporary B-tree, is in [`profile-results.md`](profile-results.md). The exact AI prompt and correctness notes are in [`sql-notes.md`](sql-notes.md).

## Task 2 — Index benchmark

Run the measured benchmark after building the database:

```powershell
uv run python Module03\bench.py
```

The script resets and cleans up its own benchmark indexes, times the dashboard three times per state, reports medians and exact plans, and tests the indexes one at a time. It amortizes the single-day lookup over 500 executions in each of five batches because an individual lookup is too fast to time reliably. In this run the date index left the dashboard plan unchanged; the order-line index changed it to index-driven lookups but made the measured dashboard about ten times slower. This is a useful negative result: the broad aggregate benefits from a sequential scan more than repeated index lookups. The captured run and interpretation are in [`benchmark-results.md`](benchmark-results.md).

The benchmark uses the Python `sqlite3` runtime (reported in its output), while the Task A and dashboard CLI plans use the separately reported SQLite CLI version. Small plan or timing differences across SQLite builds are expected.

## Task 3 — Injection drill

Run the demonstration against the local synthetic warehouse:

```powershell
uv run python Module03\injection_demo.py
```

The unsafe interpolation returns all 2,000 customer rows for the tautology payload; the bound-parameter query treats the same string as a literal value and returns no rows. The example is confined to the local lab database. Hand-written quote escaping is not reliable because query syntax, encodings, value types, and identifiers have different rules; the database driver keeps bound values separate from SQL syntax.

The captured output is in [`injection-output.txt`](injection-output.txt).

## Task 4 — Algebra to plan

One relational-algebra form for the city report is:

```text
γ city;
  COUNT_DISTINCT(customer_id) → customers,
  SUM(qty × price) → revenue
(
  σ ordered_on >= '2025-01-01' ∧ ordered_on < '2026-01-01'
  (
    customer ⋈ customer.customer_id = orders.customer_id orders
             ⋈ orders.order_id = order_line.order_id order_line
             ⋈ order_line.product_id = product.product_id product
  )
)
```

Here `σ` selects rows, `⋈` joins matching keys, and `γ` groups by city and computes aggregates. This is equivalent to the Task 1 SQL under the inner-join interpretation described above.

## Task 5 — Window and subquery rewrites

[`window-rewrites.sql`](window-rewrites.sql) includes the grouped reference, a correlated-subquery rewrite, and a `COUNT(*) OVER (PARTITION BY ...)` rewrite. All three return the same customer/count pairs. The file adds a composite index on `(customer_id, status)` so the correlated count can use indexed lookups; the window form can walk a covering index. The queries remain readable in different ways: grouping states the aggregation most directly, the correlated form reads as a per-customer lookup, and the window form retains one row per order until `DISTINCT`.

The generated data intentionally gives late orders to 400 customers (30 each); customers with zero late orders are omitted in all three versions to match the original grouped report. The verified row equality and plan comparison are summarized in [`window-rewrites-results.md`](window-rewrites-results.md). The query forms and plans can be replayed with:

```powershell
sqlite3 Module03\warehouse.db ".read Module03/window-rewrites.sql"
```

## Harvest and evidence

- [x] Reproducible `setup.sql` creates the expected dataset.
- [x] Task A predictions are checked against saved plans.
- [x] AI-assisted query candidate, query plan, and algebra are documented.
- [x] Index effects are measured and accompanied by plans.
- [x] Injection and parameter-binding behavior is executable.
- [x] Correlated and window rewrites are available for comparison.
- [x] Curiosities and references are collected in [`sql-notes.md`](sql-notes.md).
- [ ] Record the actual pod updates and neighbouring-pod comparison in `sql-notes.md`.
- [ ] Add actual class-channel/Discord share details to the notes.
- [ ] Complete the personal reflection in [`../Reflections/ref03.md`](../Reflections/ref03.md).

## Reflection

[`../Reflections/ref03.md`](../Reflections/ref03.md) is prepared with the course prompts. Complete it from your own experience, including peer interactions and your response to the AI verification exercise.
