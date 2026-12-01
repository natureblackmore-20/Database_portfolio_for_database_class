# Round 6 — Normalization decision memo

## Decision

Keep the 3NF relations as the authoritative write model. Add a precomputed reporting table only if the real read workload needs it and a freshness/refresh policy is acceptable.

## Evidence

| Measure | Normalized | Report-shaped |
|---|---:|---:|
| SQLite warm query median | 89.143 ms | 100.860 ms |
| Rows touched to change `cnc-02` site | 1 | 4,000 |
| Tables/index pages measured | 8,167,424 bytes | 14,082,048 bytes |

The two SQLite queries produced identical 350-row grouped results. The normalized plan scanned `job_part`, then searched the related job, machine, and part tables; the report plan scanned the report table through its machine index and built a temporary grouping B-tree. In this run, the denormalized query was about 13% slower and the report storage total about 72% larger than the listed normalized tables and primary/unique indexes.

DuckDB showed a different read outcome: the prejoined report query's median was 7.117 ms versus 10.698 ms for the normalized joins, again with identical results. That is a database-engine-specific result; the DuckDB export/load work is not included in query timing and the DuckDB storage comparison was not measured.

## Risks and implementation

Duplicating `site` across report rows increases write amplification and can create contradictory data if a refresh misses rows. Duplicating the current part price also changes the meaning of historical costs unless the price-at-job-time rule is explicit. Keep normalized tables as the source, then rebuild a report/cache transactionally or on a stated schedule. Monitor result freshness and compare report totals to the source query.

## Scope and caveats

These figures describe the synthetic 200,000-fact dataset, these two queries, current indexes, local machine, and warm-cache runs. They are not production benchmarks. If actual users need a different filter, grouping, or freshness target, retest that workload before choosing a materialized design.
