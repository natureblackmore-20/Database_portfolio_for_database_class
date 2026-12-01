# Module 6a - DuckDB studio notes

## Task 1 - Build

The source `Module05/normalize.db` `report_jobpart` table contains 200,000 rows and totals 2,100,000.00. Ten copies separated by 91 days produce 2,000,000 history rows from 2026-01-01 to 2028-06-27 and a sum of 21,000,000.00. The staged build in a temporary directory passed the same checks. The local `history.db` is 112,648,192 bytes; the UTF-8 base CSV is 10,801,002 bytes and has 200,000 data records plus the header.

`prepare.py` does not delete or overwrite valid existing outputs by default. It verifies their row counts and sums, while `--force` explicitly stages and replaces a rebuild.

## Task 2 - Convert

The fresh conversion in [`to-parquet-build-results.txt`](to-parquet-build-results.txt) contains 2,000,000 rows and totals 21,000,000.00. Its Snappy Parquet output is 2,403,552 bytes, about 46.9 times smaller than `history.db` by file bytes. The base CSV and expanded history file are both UTF-8-safe on Windows.

The later refresh regenerated the same rows and sum but wrote 2,462,920 bytes. Both outputs are valid; Parquet layout/size can vary with row order and write path.

## Task 3 - Race

`race.py` validates result parity before timing. Each engine is warmed once and then run in alternating order five times.

| Query | Groups | SQLite median; min-max | DuckDB median; min-max | Ratio |
|---|---:|---:|---:|---:|
| Dashboard | 350 | 1,618.5 ms; 1,579.1-1,633.6 | 19.5 ms; 18.3-22.0 | 83.2x |
| Monthly | 1,500 | 2,018.3 ms; 2,014.0-2,040.2 | 100.9 ms; 94.2-106.2 | 20.0x |

The monthly output counts distinct job IDs as jobs and also reports job-part row counts. The SQLite expression is `strftime('%Y-%m', done_on)` while DuckDB uses `strftime(done_on, '%Y-%m')`; using DuckDB's argument order in SQLite silently collapsed each machine's rows into a NULL month. Correcting the syntax made the outputs equal.

The monthly ratio is lower because monthly grouping does per-row date formatting and a distinct job aggregation; DuckDB's work is no longer only a column scan. Results are hardware, data-layout, cache, and query dependent.

## Task 4 - Plan

DuckDB `EXPLAIN ANALYZE` reports a 2,000,000-row `TABLE SCAN` over 17/17 Parquet row groups. It projects only four of seven columns (`machine_id`, `site`, `technician`, `part_price`). `HASH_GROUP_BY` reduces the scan to 350 dashboard groups. Because the file is not date-sorted and this query asks for all history, row-group statistics cannot prune the scan. The measured total was 23.0 ms in the captured run. SQLite's `EXPLAIN QUERY PLAN` is `SCAN report_history` followed by `USE TEMP B-TREE FOR GROUP BY`.

The operator row-count distinction is the useful explanation: 2 million rows enter the scan; only 350 grouped rows leave. Parquet reads fewer columns, but still must scan every row group for this unfiltered aggregate.

## Task 5 - Boundary

The boundary script ran three fresh in-memory cases for each engine and verified all values:

| Work | SQLite median (min-max) | DuckDB median (min-max) |
|---|---:|---:|
| Individual inserts | 1.0 ms (0.9-1.1) | 686.3 ms (676.8-695.2) |
| `executemany` inserts | 0.5 ms (0.5-0.6) | 402.2 ms (389.1-430.0) |
| 1,000 primary-key lookups | 1.3 ms (1.1-1.3) | 481.9 ms (459.8-501.2) |

Batching helps DuckDB but the per-row workload remains a poor fit compared with SQLite. Use DuckDB for large scans and aggregates, not an interactive request-per-row operational store.

## Task 6 - Decision

The memo to Lea Winter and Yasmin Kaya is in [`memo-to-lea-yasmin.md`](memo-to-lea-yasmin.md). It recommends SQLite for operational state and Parquet/DuckDB for the long-history report, a monitored after-shift refresh, an explicit `as_of` timestamp, and retention of point-write and lookup workloads in SQLite.

## Stretchers

### S1 - JSON

DuckDB joined the UTF-8 `devices.json` file to Parquet. The three configured machine results were Fanuc/cnc-02 420,000.00, Siemens/cnc-01 420,000.00, and Siemens/cnc-03 420,000.00.

### S2 - Row-group pruning

The unsorted Parquet has 17 row groups; each has `done_on` min 2026-01-01 and max 2028-06-27. The sorted copy's first ranges are Jan 1-Feb 25, Feb 25-Apr 22, Apr 22-Jun 16, Jun 16-Aug 12, and Aug 12-Oct 7. The bounds are monotonic, allowing a date predicate to skip groups.

Both files returned 62,160 rows and 652,680.00 for February 2026. Warm medians were 5.264 ms (unsorted) and 3.465 ms (sorted), while sizes were 2,403,552 and 5,154,309 bytes. Sorting improved this one filtered query on this run but made the file about 2.15 times larger.

### S3 - Compression

The Snappy file is 2,403,552 bytes; the Zstandard file is 1,410,910 bytes (41.3% smaller). Dashboard query medians were 22.861 ms and 22.371 ms, respectively. Both files were checked for matching row count and sum; metadata confirmed SNAPPY and ZSTD codecs.

## Homework - Refresh

Two consecutive `refresh.py --check` runs each reported 2,000,000 SQLite and Parquet rows, 21,000,000.00 sums, 2,462,920 Parquet bytes, and `check=ok`. Elapsed times were 4,998.2 ms and 5,009.4 ms. The byte counts happened to match; file bytes are not the idempotence contract.

Count plus sum detects truncation and broad aggregate drift, but does not detect equal-count substitutions, offsetting errors, altered dates that retain the sum, or a stale SQLite source. Use `as_of` metadata and, when needed, stronger partition-level or row-level validation.

## Human discussion and reflection

The nearest-pod prompts were not conducted here. Add the actual neighbour's answers and your own reactions after the studio in [`../Reflections/ref06a.md`](../Reflections/ref06a.md); the notes above are reproducible technical results, not a claim of group discussion.
