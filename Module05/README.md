# Module 5 — Normalization and Denormalization

This lab derives dependencies from a small job/part sample, decomposes the relation into a 3NF source model, then measures read, write, and storage trade-offs against report-shaped tables.

## Table of Contents

- [Learning goals](#learning-goals)
- [Reproduce the lab](#reproduce-the-lab)
- [Round 1 — Dependencies and ER views](#round-1--dependencies-and-er-views)
- [Round 2 — Anomalies](#round-2--anomalies)
- [Round 3 — 3NF decomposition](#round-3--3nf-decomposition)
- [Round 4 — Read-path profiling](#round-4--read-path-profiling)
- [Round 5 — Write and storage costs](#round-5--write-and-storage-costs)
- [Round 6 — Recommendation memo](#round-6--recommendation-memo)
- [Round 7 — Harvest and DuckDB stretcher](#round-7--harvest-and-duckdb-stretcher)
- [Evidence and remaining personal work](#evidence-and-remaining-personal-work)
- [Reflection](#reflection)

## Learning goals

1. Infer functional dependencies and candidate keys while separating domain assumptions from what a small sample proves.
2. Recognize update, insert, and delete anomalies in a relation that mixes facts about jobs, machines, and parts.
3. Decompose the relation into a lossless, constrained 3NF model and explain the role of primary and foreign keys.
4. Compare equivalent normalized and report-shaped queries using query plans and repeated warm timings.
5. Measure duplicated writes and storage, then recommend a design based on the workload rather than table count alone.
6. Use a second analytical engine to compare equivalent report results and plans.

## Reproduce the lab

Run these commands from the repository root in PowerShell. The disposable lab database is `Module05\studio.db`; the pre-existing ignored `normalize.db` is not used or overwritten.

```powershell
sqlite3 Module05\studio.db ".read Module05\setup.sql"
sqlite3 Module05\studio.db ".read Module05\report.sql"
uv run python Module05\anomaly_demo.py
uv run python Module05\benchmark.py
uv run python Module05\round5.py
sqlite3 Module05\studio.db ".read Module05\optional-six-join.sql"
uv run python Module05\duckdb_benchmark.py
```

`setup.sql` recreates the synthetic source tables and 200,000 job/part facts. `report.sql` creates the base report table. The six-join stretcher adds `vendor` and `site_dim` and rebuilds the report table with those dimensions. `round5.py` uses Python's SQLite driver for update counts and the installed SQLite CLI's `dbstat` virtual table for object sizes.

## Round 1 — Dependencies and ER views

The assumed candidate key is `(job_id, part_no)`, provided a part appears no more than once per job. The main dependencies are:

- `job_id → machine_id, technician, done_on`
- `machine_id → site`
- `part_no → part_price`

`job_id → site` is transitive through machine. The five-row sample illustrates these rules but cannot prove them: notably, the sample assigns every machine to Gütersloh. The generated dataset includes one Bielefeld machine. The assumptions, caveats, and flat/normalized Mermaid ER diagrams are in [`normalization-notes.md`](normalization-notes.md).

## Round 2 — Anomalies

Run `uv run python Module05\anomaly_demo.py`. It partially updates one of three `cnc-01` rows and leaves two conflicting site values for the same machine; it inserts a catalog part without a job into a permissive flat table; and it deletes the last `P-0002` fact, losing its only stored price. A separate catalog insert shows that the part can exist independently after decomposition.

The exact output is in [`anomaly-results.txt`](anomaly-results.txt). These examples depend on the deliberately loose five-row table; the production-like 3NF DDL adds explicit keys, `NOT NULL`, and foreign keys.

## Round 3 — 3NF decomposition

[`setup.sql`](setup.sql) builds `machine`, `job`, `part`, and the associative `job_part` relation from the flat generator. The composite `job_part` key columns are both `NOT NULL`; foreign-key enforcement is enabled before inserts. [`build-results.txt`](build-results.txt) records 20,000 jobs, 50 machines, 10 catalog parts, 200,000 job-part rows, and zero foreign-key violations.

The generator's `k` sequence runs from 1 through 10, so this dataset has 10 distinct part numbers even though the part-number expression can name 40. See [the normal-form reasoning](normalization-notes.md#normal-forms).

## Round 4 — Read-path profiling

[`benchmark.py`](benchmark.py) verifies the grouped outputs are identical, prints each SQLite query plan, warms both paths, then alternates three executions per query. In this run the normalized query returned 350 groups with an 89.143 ms median; the denormalized table returned the same groups with a 100.860 ms median. The normalized plan scanned `job_part` and looked up job, machine, and part rows; the report plan scanned `report_jobpart` through its machine index and used a temporary B-tree for grouping.

The result is workload- and cache-specific, not a universal rule that joins are faster. Full output: [`benchmark-results.txt`](benchmark-results.txt).

## Round 5 — Write and storage costs

[`round5.py`](round5.py) updates one normalized machine row and all report rows that duplicate its site. Here the normalized update touched **1** row; the report update touched **4,000**. `dbstat` measured 8,167,424 bytes for the four normalized tables and their primary/unique indexes, versus 14,082,048 bytes for the report table and its machine index. The flat table plus machine index used 14,890,768 bytes.

These are object page totals for this generated database, not an isolated filesystem benchmark. The complete measurements are in [`round5-results.txt`](round5-results.txt).

## Round 6 — Recommendation memo

For a write-capable source of truth, keep the 3NF model: job, machine, and part facts each have one authoritative row, with the job-part relation carrying the association. Do not copy machine site or current catalog price into every source fact merely to remove joins.

For this measured SQLite dashboard, the tested report table did not improve the query: its warm median was about 13% slower, and it required 4,000 duplicated site writes for one machine change. Keep the report path only if another workload demonstrates a benefit. If a separate analytical engine or dashboard later justifies pre-aggregation, treat that output as a rebuildable cache with a documented refresh/consistency policy, not as the authoritative data.

The conclusion is specific to these generated rows, indexes, query, and warm-run method. The tested engines and object sizes do not establish production latency or total operational cost. [`recommendation-memo.md`](recommendation-memo.md) contains the decision and caveats.

## Round 7 — Harvest and DuckDB stretcher

The optional six-table query joins job, machine, site dimension, job-part, part, and vendor, then compares grouped results with a denormalized report table. It returns 3,500 groups totaling 722,610.0 in both paths; each direction of `EXCEPT` finds zero mismatched groups. See [`optional-six-join.sql`](optional-six-join.sql) and [`optional-six-join-results.txt`](optional-six-join-results.txt).

[`duckdb_benchmark.py`](duckdb_benchmark.py) exports the same SQLite rows to temporary CSV files, loads them into in-memory DuckDB, checks the complete grouped outputs for equality, prints concise plan summaries, and alternates three warm query runs. DuckDB returned 350 matching groups. The normalized median was 10.698 ms; the report-table median was 7.117 ms. CSV export and table loading are outside the timed query runs; the timings are not directly comparable to SQLite's.

For the harvest, five verified curiosities are recorded in [the notes](normalization-notes.md#curiosities-collected): `CROSS JOIN` row multiplication, text-formatted source prices, the ten-part generator limit, a nullable orphan accepted by loose DDL, and an index scan that can be slower than a table scan. Peer exchange answers remain blank until an actual discussion occurs.

## Evidence and remaining personal work

Runnable scripts, SQL, and captured outputs are linked above. The sample/domain assumptions and the measured results are explicitly separated. No pod exchange, instructor interaction, or personal reaction is claimed. Add actual peer answers and personal observations in [`../Reflections/ref05.md`](../Reflections/ref05.md).

## Reflection

Use the portfolio's [reflection template](../Reflections/TEMPLATE.md) and add your experience to [`../Reflections/ref05.md`](../Reflections/ref05.md) after the studio.
