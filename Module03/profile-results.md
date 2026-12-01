# Task 1 — Profile results

The database was rebuilt from [`setup.sql`](setup.sql), with no benchmark indexes present. The CLI plan came from SQLite 3.53.4; the complete raw CLI output is in [`profile-results.txt`](profile-results.txt).

## Plan prediction and observation

Expected before execution: scan `order_line`, then use integer-primary-key lookups for the order, customer, and product rows. The order-date filter cannot drive a search because the starter schema has no date index. Grouping, distinct counting, and final ordering may require temporary B-trees.

Observed:

```text
QUERY PLAN
|--SCAN ol
|--SEARCH o USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
|--USE TEMP B-TREE FOR GROUP BY
|--USE TEMP B-TREE FOR count(DISTINCT)
`--USE TEMP B-TREE FOR ORDER BY
```

`order_line` is the outer full scan. For each line, SQLite fetches the referenced order, customer, and product by their integer primary keys. It then uses temporary B-trees for grouping, distinct customer counting, and revenue ordering.

## Result rows

| City | Distinct customers | Revenue |
|---|---:|---:|
| Bielefeld | 500 | 11,242,176.00 |
| Gütersloh | 500 | 8,422,344.00 |
| Münster | 500 | 5,493,504.00 |
| Paderborn | 500 | 2,815,656.00 |

The four groups account for all 2,000 customers. The year filter is half-open (`>= 2025-01-01` and `< 2026-01-01`), so it includes every date in 2025 and no date in 2026. `COUNT(DISTINCT customer_id)` avoids counting a customer once per order line.
