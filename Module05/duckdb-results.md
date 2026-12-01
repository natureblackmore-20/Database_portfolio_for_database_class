# DuckDB stretcher results

DuckDB 2.0.0 loaded the generated SQLite tables into memory from temporary CSV files. The query benchmark starts after export and loading. The full grouped outputs matched exactly and each path returned 350 groups.

| Path | Warm runs (ms) | Median |
|---|---|---:|
| Normalized joins | 12.279, 10.698, 10.025 | 10.698 ms |
| Denormalized report | 6.742, 7.436, 7.117 | 7.117 ms |

The normalized plan used sequential scans with hash joins and a hash group-by; the report plan sequentially scanned the prejoined table and used a hash group-by. DuckDB preferred the denormalized query for this run, unlike the SQLite measurements. See [`duckdb_benchmark.py`](duckdb_benchmark.py) to regenerate result equality checks, plan summaries, and timings. These warm query timings exclude CSV export and table loading and should not be compared directly to SQLite's timings.
