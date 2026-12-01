# Module 6a - The Analytical Engine (DuckDB)

This studio extends Module 5's 200,000-row report into ten 91-day quarters, then compares SQLite's row-oriented operational store with DuckDB scanning Parquet. The source `Module05/normalize.db` is read-only input; generated databases, CSV, and Parquet files stay local and are excluded from Git.

## Table of Contents

- [Learning goals](#learning-goals)
- [Reproduce the studio](#reproduce-the-studio)
- [Task 1 - Build the history](#task-1---build-the-history)
- [Task 2 - Convert to Parquet](#task-2---convert-to-parquet)
- [Task 3 - Race the engines](#task-3---race-the-engines)
- [Task 4 - Explain the plan](#task-4---explain-the-plan)
- [Task 5 - Measure the boundary](#task-5---measure-the-boundary)
- [Task 6 - Decide](#task-6---decide)
- [Stretchers](#stretchers)
- [Homework and refresh pipeline](#homework-and-refresh-pipeline)
- [Evidence and remaining personal work](#evidence-and-remaining-personal-work)
- [Reflection](#reflection)

## Learning goals

1. Move a table from SQLite to Parquet reproducibly, from a script.
2. Run the same aggregate in SQLite and DuckDB and report the difference honestly with interleaved runs and medians.
3. Read `EXPLAIN ANALYZE` and identify the operator and row count that dominate.
4. State with a number where DuckDB is the wrong engine.
5. Recommend what moves to the analytical copy and explain how that copy stays fresh.

## Reproduce the studio

Run from the repository root in PowerShell. `prepare.py` verifies existing outputs without overwriting them; use `--force` only when intentionally rebuilding them.

```powershell
uv run python Module06a\prepare.py
uv run python Module06a\to_parquet.py --force
uv run python Module06a\race.py
uv run python Module06a\plan.py
uv run python Module06a\boundary.py
uv run python Module06a\json_read.py
uv run python Module06a\sort_parquet.py --force
uv run python Module06a\compression.py --force
uv run python Module06a\refresh.py --check
uv run python Module06a\refresh.py --check
```

`prepare.py` reads Module 5's `report_jobpart`, creates ten copies shifted by 91 days, and writes the base 200,000 rows as UTF-8 CSV. `to_parquet.py` expands that CSV to 2,000,000 Parquet rows. The benchmark and stretcher timings below were captured before the final refresh, against the CSV-produced Parquet artifact. Refreshing from `history.db` preserves the rows and aggregate checksum but may write a different Parquet layout and file size.

## Task 1 - Build the history

The source report has 200,000 rows and a `SUM(part_price)` of 2,100,000.00. The ten-quarter expansion uses `job_id + quarter * 1,000,000` and `done_on + quarter * 91 days`, producing 2,000,000 rows from 2026-01-01 through 2028-06-27 with a checksum of 21,000,000.00. The CSV contains the original quarter and is 10,801,002 bytes in this run.

The generated SQLite file is 112,648,192 bytes. Its table, row count, date range, and sum were checked read-only. [`prepare-build-results.txt`](prepare-build-results.txt) records a fresh temporary build; [`prepare-results.txt`](prepare-results.txt) records the safe verification of the existing local outputs. The source database attachment is read-only.

## Task 2 - Convert to Parquet

[`to_parquet.py`](to_parquet.py) reads the UTF-8 CSV, cross-joins ten quarter offsets, writes Snappy Parquet, and checks its row count and `SUM(part_price)` against `history.db`. Both contain 2,000,000 rows and sum to 21,000,000.00. The Task 2 Parquet file was 2,403,552 bytes, about 46.9 times smaller than `history.db` by file bytes. See [`to-parquet-build-results.txt`](to-parquet-build-results.txt).

The Windows CSV encoding is explicit: `prepare.py` writes UTF-8 and DuckDB reads UTF-8. This prevents a Windows ANSI code page from turning `ü` in `Gütersloh` into invalid UTF-8.

## Task 3 - Race the engines

[`race.py`](race.py) checks equivalent result rows before timing, warms each query once, then alternates SQLite and DuckDB five times. It reports medians and min-max spreads. The monthly query counts distinct `job_id` values as jobs and separately counts job-part rows; `COUNT(*)` alone would count parts, not jobs. SQLite and DuckDB use different `strftime` argument orders, so the SQL is engine-specific while the aggregate result is checked for equality.

| Aggregate | Matching result rows | SQLite median (spread) | DuckDB median (spread) | SQLite / DuckDB |
|---|---:|---:|---:|---:|
| Dashboard | 350 | 1,618.5 ms (1,579.1-1,633.6) | 19.5 ms (18.3-22.0) | 83.2x |
| Monthly | 1,500 | 2,018.3 ms (2,014.0-2,040.2) | 100.9 ms (94.2-106.2) | 20.0x |

The monthly ratio is lower because `strftime` and `COUNT(DISTINCT job_id)` add per-row work to the analytical query. These are local warm-run measurements, not universal engine constants. Full output: [`race-results.txt`](race-results.txt).

## Task 4 - Explain the plan

[`plan.py`](plan.py) runs `EXPLAIN ANALYZE` on the dashboard aggregate; [`plan-results.txt`](plan-results.txt) preserves the output and [`sqlite-plan-results.txt`](sqlite-plan-results.txt) contains SQLite's access plan.

DuckDB's measured `TABLE SCAN` reads 2,000,000 rows from all 17 of 17 row groups and projects only `machine_id`, `site`, `technician`, and `part_price`. `HASH_GROUP_BY` reduces those rows to 350 groups. The scan is unavoidable for this full-history aggregate because the unsorted file's date statistics span the entire history in every row group. SQLite similarly scans `report_history` and builds a temporary B-tree for grouping. `EXPLAIN ANALYZE` reports a total time of 23.0 ms in this run; operator timings and cache state vary between runs.

## Task 5 - Measure the boundary

[`boundary.py`](boundary.py) measures 1,000 single-row inserts, 1,000 `executemany` inserts, and 1,000 point lookups over three runs. It verifies the row count, sum, and each looked-up value for each engine.

| Work | SQLite median | DuckDB median |
|---|---:|---:|
| 1,000 individual inserts | 1.0 ms | 686.3 ms |
| 1,000 `executemany` inserts | 0.5 ms | 402.2 ms |
| 1,000 point lookups | 1.3 ms | 481.9 ms |

Batching makes DuckDB's inserts faster, but does not close the gap for this request-per-row workload. DuckDB is the wrong tool here: SQLite handles the same small writes and indexed point lookups in milliseconds, while DuckDB takes hundreds of milliseconds. Captured ranges and validation: [`boundary-results.txt`](boundary-results.txt).

## Task 6 - Decide

The recommendation is to keep SQLite authoritative for operational writes and point requests, and move the long-history aggregate to a rebuildable Parquet copy. The memo specifies the measured sizes and timings, refresh ownership, stale-copy behavior, and the OLTP workload that should not move: [`memo-to-lea-yasmin.md`](memo-to-lea-yasmin.md).

## Stretchers

### S1 - Read JSON

[`json_read.py`](json_read.py) writes a UTF-8 device JSON file and joins it to the Parquet history in DuckDB. The three configured machines return 420,000.00 each; see [`json-results.txt`](json-results.txt). This demonstrates file interoperability, not that JSON files are preferable to validated database columns.

### S2 - Row-group statistics

[`sort_parquet.py`](sort_parquet.py) writes a date-sorted copy, checks that the full data and one-month query match, reads `parquet_metadata`, and times the same date-filtered query. The unsorted file's 17 row groups each span 2026-01-01 through 2028-06-27. The sorted file has date-ordered row-group ranges; the first five span roughly two months each. In this run the February query returned 62,160 rows and 652,680.00 in both copies; its median was 5.264 ms unsorted and 3.465 ms sorted. The sorted file was larger (5,154,309 vs 2,403,552 bytes), illustrating that clustering for pruning and compression size are distinct trade-offs. See [`sort-results.txt`](sort-results.txt).

### S3 - Zstandard compression

[`compression.py`](compression.py) creates and verifies a Zstandard copy and compares the same dashboard query. Snappy used 2,403,552 bytes; Zstandard used 1,410,910 bytes, a 41.3% reduction. The measured medians were 22.861 ms and 22.371 ms respectively, so this run shows a smaller file without a meaningful query-time change. See [`compression-results.txt`](compression-results.txt).

## Homework and refresh pipeline

The core homework's Zstandard copy and refresh paragraph are completed above and in the memo. The optional intense-track [`refresh.py`](refresh.py) rebuilds Parquet from `history.db` through a temporary UTF-8 CSV, checks row count and `SUM(part_price)`, then atomically publishes only a matching file. Two `--check` runs both returned 2,000,000 rows and 21,000,000.00; each produced 2,462,920 bytes in this environment. See [`refresh-results.txt`](refresh-results.txt).

`--check` catches truncation, missing rows, and broad sum changes. It is not a cryptographic checksum: equal-count substitutions, offsetting value errors, changed dates with an unchanged sum, and an outdated `history.db` can still pass. Monitor the last successful refresh time and compare business-level slices if stronger validation is required. File bytes may vary with row order or writer version even when the data checks match.

## Evidence and remaining personal work

Scripts and captured outputs above cover the build, conversion, race, physical plan, OLTP boundary, decision memo, and all three stretchers. Generated `.db`, `.csv`, and `.parquet` files are ignored and are not part of this coursework commit.

The nearest-pod discussions and personal reactions must come from the actual studio. They are intentionally not invented; record them in [`../Reflections/ref06a.md`](../Reflections/ref06a.md).

## Reflection

Use the portfolio's [reflection template](../Reflections/TEMPLATE.md) and complete [`../Reflections/ref06a.md`](../Reflections/ref06a.md) after the session.
