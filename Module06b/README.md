# Module 6b — Polyglot Persistence and the Decision

This studio tests the boundary between local and server databases, uses SQLite JSON and a key-value benchmark, and writes a workload-based storage decision. Technical exercises and evidence are included; live class-server access and peer discussion are clearly distinguished where they could not be verified here.

## Table of Contents

- [Learning goals](#learning-goals)
- [Reproduce the exercises](#reproduce-the-exercises)
- [Task 1 — The boundary](#task-1--the-boundary)
- [Task 2 — The shape](#task-2--the-shape)
- [Task 3 — Decision record and defence](#task-3--decision-record-and-defence)
- [Project ticket](#project-ticket)
- [Theory appendix](#theory-appendix)
- [Evidence and remaining personal work](#evidence-and-remaining-personal-work)

## Learning goals

1. Store semi-structured JSON in SQLite, query it with `json_extract` and `json_each`, and use an expression index.
2. Implement and measure a key-value access pattern against SQLite.
3. Explain ACID, BASE, and CAP in terms of local and server workloads.
4. Choose an engine per workload and defend the choice with measurements.
5. Explain what changes when the same data lives on a shared server.

## Reproduce the exercises

Run from the repository root in PowerShell:

```powershell
uv run python Module06b\sqlite_boundary_demo.py
uv run python Module06b\json_bench.py
uv run python Module06b\kv_compare.py
```

The generated `polyglot.db`, SQLite session database, and shelve files are local artifacts and are excluded from Git. The scripts rebuild their own tables and verify their outputs.

## Task 1 — The boundary

### Shared-server observations

The supplied shared PostgreSQL credentials are distributed through the course LMS and were not available in this repository session, so no pgweb login, server insert, or two-device PostgreSQL concurrency result is claimed. These are the three architecture-level observations from the exercise:

1. **Easier:** approved clients can use one centrally managed database without copying a database file between machines.
2. **Harder:** clients need the correct host, port, database, credentials, network path, and a running server.
3. **New failure mode:** a server-process or network outage can prevent all clients from querying; pgweb remaining online does not restore PostgreSQL.

These are expected trade-offs, not observations from a live class-server session. The connection and insert should still be exercised with the course-provided credentials.

### Verified SQLite fallback

[`sqlite_boundary_demo.py`](sqlite_boundary_demo.py) uses two connections to the same temporary SQLite file. The first takes a write lock with `BEGIN IMMEDIATE`; the second gets `database is locked` while the first transaction is open, then succeeds after the first commits. The final counter value is checked. This demonstrates local writer serialization, **not** PostgreSQL row locking or two separate browser clients. Captured output: [`sqlite-boundary-results.txt`](sqlite-boundary-results.txt).

## Task 2 — The shape

### JSON document in SQLite

[`json_bench.py`](json_bench.py) creates 1,000 device rows with a JSON validity constraint. It queries scalar paths, expands an object with `json_each`, and builds an expression index on `json_extract(meta, '$.vendor')`.

The indexed expression returns the same Fanuc rows as `meta ->> 'vendor'`, but SQLite uses the index only for the expression that matches its definition. The shorthand is a different expression and scans the table. Captured plans and row-count checks are in [`json-bench-results.txt`](json-bench-results.txt).

**What each shape buys:** a JSON document accepts new vendor-specific fields without adding a column for every field; a key-value store offers direct lookup by one key; relational tables offer typed columns, constraints, joins, transactions, and queries across records. JSON in SQLite is a middle path: valid JSON stays beside relational device data, but path values do not receive ordinary column-level types and the expression index is tied to the exact query expression. In the captured run, SQLite found 334 Fanuc devices; the matching `json_extract` query used the index, while `->>` scanned the table.

### Key-value session comparison

[`kv_compare.py`](kv_compare.py) measures 20,000 shelf assignments/lookups and SQLite `executemany` writes plus indexed primary-key lookups. In this run the batch SQLite write took under a second while the shelf assignment loop took tens of seconds; shelve reads were sub-second and SQLite lookups took about a second. The reported backend was `dbm.sqlite3`. The exact four timings and backend are in [`kv-results.txt`](kv-results.txt); use order-of-magnitude comparisons, not apparent decimal precision.

The write timings are not identical durability units: the shelf performs individual key assignments, while SQLite commits one batch. The platform's `shelve` backend is itself SQLite in this run, so these numbers compare APIs and write patterns, not independent database engines. `shelve` is a Python-specific local mapping and does not expose SQL joins or aggregates; for example, it cannot issue a SQL query to count sessions by user, so application code would have to iterate and aggregate values. SQLite takes more query/schema setup but can aggregate sessions, enforce constraints, and transact related changes. For this dashboard, the decision record selects SQLite so session state can use the same transactional relational engine; revisit the choice if measurements show the simpler shelf meets a real requirement better.

## Task 3 — Decision record and defence

| Workload | Engine | Why | Evidence | Cost accepted | What breaks if stale or missing? |
|---|---|---|---|---|---|
| Month-end report over two years | Parquet + DuckDB | Columnar scan is much faster for the analytical aggregate and does not occupy the operational SQLite writer. | Module 6a: 2,000,000 rows; dashboard medians 1,618.5 ms in SQLite and 19.5 ms in DuckDB (83.2x); Parquet 2,403,552 bytes. | Rebuild and monitor a separate copy; it may represent the last successful refresh, not current operational data. | Rebuild the Parquet copy; label the report with its refresh time. |
| Sensor/job ingest every 30 seconds; crash must not lose rows | SQLite at the edge | Local ACID transactions plus the Module 4 idempotent `(sensor_id, ts)` UPSERT support safe replay. | Module 4: first ingest inserted 4 rows; identical replay changed 0; final count stayed 4. | Backups and device-level operations remain the application's responsibility. | If the local file is lost before backup/export, unreplicated readings are lost; replay helps only if the source still has them. |
| Vendor metadata that gains fields | SQLite JSON column | `json_valid` accepts only JSON; an expression index speeds the specific vendor filter while the relational row remains joinable. | This module: verified `SEARCH ... USING INDEX ix_device_vendor` for `json_extract`, and a scan for `->>`; both returned the same number of rows. | JSON paths are less strongly typed; queries must use the indexed expression exactly. | Invalid JSON is rejected; missing metadata removes vendor attributes until restored from its source. |
| Dashboard session state | SQLite | It supports key lookup plus transactions and later SQL queries across sessions; the shelf is a simpler mapping but Python-specific. | In this run, batched SQLite writes took under 1 s versus tens of seconds for shelve; shelf reads were sub-second and SQLite lookups took about 1 s. The shelf used `dbm.sqlite3`; see [`kv-results.txt`](kv-results.txt). | More schema and SQL than a key-value mapping; the measured timings are specific to this machine/backend and the write batching differs. | Missing session state requires users to sign in or restore their filters; it must not affect authoritative machine data. |
| *(Optional)* Concurrent users on the network | PostgreSQL server, if the live class exercise confirms the need | A shared server centralizes access and handles concurrent clients, but adds credentials, network, and server availability dependencies. | No live PostgreSQL test was possible here; the SQLite fallback result is not evidence about PostgreSQL concurrency. | Server operations, authentication, and network availability. | Server/network outage blocks connected clients until service returns. |

### One-engine answer

If Kortmann could run only one engine for this small local-first workload, choose **SQLite**. It supports the durable ingest, JSON metadata, and session lookups without a separate service, and the Module 4 replay test demonstrates idempotent ingestion. The first compromise is the month-end report: in the measured two-million-row run, SQLite took 1,618.5 ms versus DuckDB's 19.5 ms for the dashboard aggregate. If that latency violates the actual reporting target, keep the specialized Parquet/DuckDB copy rather than pretending one engine is equally good at both jobs.

### Defence and post-discussion change

No pod exchange took place during this repository task, so defence notes and a post-discussion row change are intentionally left for the actual discussion:

- Pod questions/critique: _complete after the discussion._
- Row changed and why: _complete after the discussion._
- Personal reaction: _complete in `Reflections/ref06b.md`._

## Project ticket

The one-paragraph candidate is in [`project-ticket.md`](project-ticket.md). It uses the portfolio's existing synthetic telemetry story, names a maintenance decision and first query, and identifies a reproducible source. It is explicitly a fictional starter; personalize or replace it before the kickoff.

## Theory appendix

- **ACID** describes transaction guarantees: atomicity, consistency, isolation, and durability. The SQLite UPSERT keeps replayed rows stable; a transaction commit makes related writes durable as a unit.
- **BASE** describes a deliberate distributed-system trade: basically available, soft state, eventually consistent. It is not a synonym for all non-relational storage.
- **CAP** concerns a network partition: while disconnected, a distributed system must favor consistency (possibly refusing requests) or availability (possibly serving stale data). A single machine has no distributed partition, but a server adds process and network failure modes.
- **Schemaless is not schema-free:** `json_valid`, documented keys, and an expression index form a schema contract. Flexible JSON avoids a migration for every new field, but shifts typing and query discipline to the application.

## Evidence and remaining personal work

- [x] JSON paths, `json_each`, expression-index plan, non-matching expression plan, and result parity.
- [x] SQLite two-connection writer-lock fallback and final-value check.
- [x] Key-value and SQLite timings with row/value verification.
- [x] Decision record with evidence from Modules 4, 6a, and this module.
- [x] Project-ticket candidate based on the existing reproducible course story.
- [ ] Run the shared PostgreSQL connection/insert and two-device writer exercise with LMS credentials.
- [ ] Conduct the pod defence and record what changed.
- [ ] Personalize the project ticket and write the actual reflection in `Reflections/ref06b.md`.
