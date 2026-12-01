# Module 4 — Data Integrity, Constraints & Edge Triggers

This module moves integrity rules into SQLite: strict typing, constraints, generated values, replay-safe ingestion, triggers, and read-only access.

## Table of Contents

- [Learning Goals](#learning-goals)
- [Study and pod work](#study-and-pod-work)
- [Task A — Acceptance test](#task-a--acceptance-test)
- [Task B — Share with another pod](#task-b--share-with-another-pod)
- [Build the edge database](#build-the-edge-database)
- [Task 1 — Prove the constraints](#task-1--prove-the-constraints)
- [Task 2 — Idempotent UPSERT ingestion](#task-2--idempotent-upsert-ingestion)
- [Task 3 — Alarm and audit triggers](#task-3--alarm-and-audit-triggers)
- [Task 4 — Access control without a server](#task-4--access-control-without-a-server)
- [Task 5 — Break the alarm stretcher](#task-5--break-the-alarm-stretcher)
- [Evidence and remaining personal work](#evidence-and-remaining-personal-work)
- [Reflection](#reflection)

## Learning Goals

1. Define `NOT NULL`, `UNIQUE`, `CHECK`, primary/foreign keys, and `STRICT` tables.
2. Derive values with generated columns.
3. Use triggers to raise alarms and audit value changes.
4. Ingest replayed edge data idempotently with `UPSERT`.
5. Explain SQLite's lack of server-side `GRANT`s and demonstrate read-only controls.

Runnable scripts and captured outcomes provide technical evidence for these goals. Pod discussion and personal reflection are marked separately and are not represented as completed.

## Study and pod work

[`integrity-notes.md`](integrity-notes.md) collects integrity-layer notes, sources, verified answers, and curiosities. [`acceptance-results.txt`](acceptance-results.txt) preserves the unconstrained/strict acceptance tests and exact SQLite error messages.

### Task A — Acceptance test

The unconstrained table accepts all three supplied rows, including `9000`, a text value in a `REAL` column, an unknown metric, and a negative value. The strict example then demonstrates type, key, and domain rejection. It also checks `NULL` against a `CHECK` and shows why a separate `NOT NULL` is needed. See [`acceptance_demo.py`](acceptance_demo.py) and its captured [results](acceptance-results.txt).

**Still personal:** add the strange inserts you tried during your own study and the exact surprise you brought back to the pod.

### Task B — Share with another pod

**Still personal:** record which constraint the neighbouring pod found hardest, the agreed points, and any unresolved question posted to `#sql-questions`. No group discussion or post is claimed here.

## Build the edge database

Run from the repository root in PowerShell:

```powershell
sqlite3 Module04\edge.db ".read Module04/setup.sql"
sqlite3 Module04\edge.db ".read Module04/triggers.sql"
```

`setup.sql` creates the `STRICT` sensor/reading tables and seeds three sensors. `triggers.sql` adds the natural key index, alarm and audit tables, and triggers. `edge.db` is generated locally and ignored by Git.

SQLite's foreign-key enforcement is per connection, so every Python writer enables `PRAGMA foreign_keys = ON`; the CLI exercise does so in its SQL script. SQLite CLI is 3.53.4 and the Python runtime used for captured tests is SQLite 3.50.4. Both support `STRICT` tables and generated columns.

## Task 1 — Prove the constraints

Run:

```powershell
uv run python Module04\acceptance_demo.py
```

The script records the unconstrained values and then shows exact rejections for the value range, strict type, metric domain, primary key, foreign key, composite `UNIQUE`, and positive interval rules. It verifies the virtual `energy_j` value and the `CHECK`/`NULL` behavior. Detailed output is in [`acceptance-results.txt`](acceptance-results.txt).

The supplied generated expression is `value * interval_s`. It is only physically an energy in joules when `value` is power in watts. The sample metric set contains temperature, vibration, and spindle load, so `energy_j` is an arithmetic demonstration here, not a meaningful energy reading for every metric.

## Task 2 — Idempotent UPSERT ingestion

Run the same CSV ingestion twice:

```powershell
uv run python Module04\ingest.py
uv run python Module04\ingest.py
```

[`ingest.py`](ingest.py) uses `executemany` with the unique `(sensor_id, ts)` key and updates only when a replay actually differs. The first run inserts four rows; the second makes zero changes and leaves exactly four rows. The no-op guard prevents an identical replay from creating a false audit record. Captured runs are in [`ingest-trigger-results.txt`](ingest-trigger-results.txt).

```sql
ON CONFLICT(sensor_id, ts) DO UPDATE SET
    value = excluded.value,
    interval_s = excluded.interval_s
WHERE reading.value IS NOT excluded.value
   OR reading.interval_s IS NOT excluded.interval_s;
```

## Task 3 — Alarm and audit triggers

After ingestion, run:

```powershell
sqlite3 Module04\edge.db ".read Module04/trigger-demo.sql"
uv run python Module04\bench_triggers.py
```

The `AFTER INSERT` trigger adds an alarm for vibration above 2.0 mm/s. Updating that reading creates an audit row; the audit trigger ignores no-op value updates, and guard triggers reject direct audit-row updates or deletes. [`trigger-demo.sql`](trigger-demo.sql), [`audit_immutability_demo.py`](audit_immutability_demo.py), and the captured [alarm, audit, and row-count output](ingest-trigger-results.txt) show these effects.

The 10,000-row benchmark uses an in-memory database and high-vibration readings so the alarm trigger inserts 10,000 alarm rows. In this run the median was 17.483 ms without the alarm trigger and 59.622 ms with it (about 241% overhead). This includes the cost of the alarm inserts and excludes file-sync I/O; it is a repeatable comparison, not a production latency estimate. See [`bench_triggers.py`](bench_triggers.py) and [`trigger-benchmark-results.md`](trigger-benchmark-results.md).

## Task 4 — Access control without a server

Create the reporting view before restricting access, then test read-only connections:

```powershell
sqlite3 Module04\edge.db ".read Module04/access-control.sql"
uv run python Module04\access_control_demo.py
```

`mode=ro` permits the `machine_health` view query and rejects `DELETE`. `PRAGMA query_only=ON` also rejects writes for that connection. The captured results are in [`access-control-results.txt`](access-control-results.txt).

On Unix-like systems, a file-level test can use `chmod 444` and restore with `chmod 644`. On Windows, run [`readonly-acl-demo.ps1`](readonly-acl-demo.ps1); it makes a disposable database copy, applies a read-only NTFS ACL, proves a read-only `SELECT` works and a write-capable connection is blocked, then restores access and removes only that copy. The test output is also captured in the results file.

PostgreSQL can authenticate users and grant read/write rights to individual schemas, tables, and views. SQLite has no internal users or roles: OS permissions protect the whole database file. That is a reasonable boundary for a single-user local gateway controlled by its OS account, but it does not isolate tenants in a web service where application processes share file credentials and can bypass view-level restrictions.

## Task 5 — Break the alarm stretcher

Run:

```powershell
uv run python Module04\trigger_timing_demo.py
```

The `BEFORE INSERT` variant uses `RAISE(ABORT, ...)` and rejects the high-vibration reading, leaving no reading and no alarm. The normal `AFTER INSERT` policy accepts a valid reading and records an alarm. The difference is intentional: this rule is an alert, not a reason to discard valid telemetry. Captured output is in [`trigger-timing-results.txt`](trigger-timing-results.txt).

## Evidence and remaining personal work

- [x] `STRICT` schema, generated column, primary/foreign keys, `UNIQUE`, `CHECK`, and `NOT NULL`.
- [x] Acceptance tests with exact rejection messages and `NULL` behavior.
- [x] `UPSERT` CSV loader run twice with a stable row count.
- [x] Alarm and audit triggers with captured output.
- [x] 10,000-row trigger-cost comparison.
- [x] Read-only view and connection demonstrations; Windows ACL test on a disposable copy.
- [x] `BEFORE` versus `AFTER` trigger policy experiment.
- [x] Technical study notes and references in [`integrity-notes.md`](integrity-notes.md).
- [ ] Record the actual 20-minute pod study and neighbouring-pod exchange.
- [ ] Add actual unresolved questions or course-channel posts.
- [ ] Complete the personal reflection in [`../Reflections/ref04.md`](../Reflections/ref04.md).

## Reflection

Use [`../Reflections/ref04.md`](../Reflections/ref04.md) to record your own learning, discussion, and response to the constraint/trigger tests.
