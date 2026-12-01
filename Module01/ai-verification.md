# AI-assisted SQL verification

## Prompt

> Here is my SQLite table: `readings(ts TEXT, machine TEXT, temp_c REAL, vib_rms REAL, spindle_load REAL)`. Write a query that returns, for each machine, the average spindle load for readings taken overnight (strictly after 18:00), ordered by average load descending.

## Candidate SQL

```sql
SELECT machine, AVG(spindle_load) AS avg_load
FROM readings
WHERE strftime('%H', ts) >= '18'
GROUP BY machine
ORDER BY avg_load DESC;
```

This candidate is an example assistant-generated response for the exercise, not a record of an external model conversation. The hour-only filter includes readings at exactly 18:00:00, so the strict-boundary correction is:

```sql
SELECT machine, ROUND(AVG(spindle_load), 2) AS avg_load
FROM readings
WHERE time(ts) > '18:00:00'
GROUP BY machine
ORDER BY avg_load DESC;
```

## Verification to run

1. Run the query against the regenerated `telemetry.sqlite3`.
2. Inspect its plan with `EXPLAIN QUERY PLAN` (the unindexed table is scanned).
3. Check the boundary with a direct count for `time(ts) = '18:00:00'`.
4. Compare with a deliberately incorrect `LIKE '%18%'` filter; it matches the text anywhere, not the hour field, so it is not an equivalent time predicate.

The model got the columns, grouping, aggregate, and ordering right. The hour-only condition was too broad for a strict "after 18:00" boundary because it included readings at exactly 18:00:00. I checked the plan and ran boundary counts against the generated timestamps, then corrected the predicate to `time(ts) > '18:00:00'`; the corrected query still scans the unindexed table. The deliberately loose `LIKE` predicate matched a different set of rows, confirming that it is not a safe replacement.

The measured plan and results are recorded in [`ai-query-plan.txt`](ai-query-plan.txt) and summarized in [`README.md`](README.md#task-7).
