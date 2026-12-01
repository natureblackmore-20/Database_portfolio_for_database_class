# Module 1 — Introduction and Local-First Foundations

This module uses synthetic machine-shop telemetry to explore local-first data, SQLite, SQL, and verification of AI-generated queries.

## Table of Contents

- [Learning Goals](#learning-goals)
- [Task 1 — Portfolio and story seed](#task-1)
- [Task 2 — Git, Markdown, and pod collaboration](#task-2)
- [Task 3 — Reproducible Python toolchain](#task-3)
- [Task 4 — SQLite shell tour](#task-4)
- [Task 5 — SQL Island](#task-5)
- [Task 6 — Generate, load, and query telemetry](#task-6)
- [Task 7 — Verify an AI-generated query](#task-7)
- [Task 8 — Publish data with Datasette](#task-8)
- [Task 9 — SQLite shell power moves](#task-9)
- [Task 10 — Datasette filters and JSON API](#task-10)
- [Task 11 — Datasette Lite and sqlite-utils](#task-11)
- [Evidence checklist](#evidence-checklist)
- [Reflection](#reflection)

## Learning Goals

### LG1 — Course model

Explain the class's challenge- and project-based learning philosophy, portfolio assessment, and the idea that a first-time course has a "moving bar."

**Evidence:** [Task 1](#task-1), [Task 2](#task-2), and the [Reflection](../Reflections/ref01.md).

### LG2 — Portfolio

Set up a personal GitHub portfolio with a clear first commit and a `.gitignore` that excludes local databases and secrets.

**Evidence:** [Task 1](#task-1), [Task 2](#task-2), and the [root `.gitignore`](../.gitignore).

### LG3 — Reproducible tools

Set up and verify the course toolchain with a fixed Python version, SQLite, DuckDB, Datasette, and supporting libraries.

**Evidence:** [Task 3](#task-3), [`pyproject.toml`](../pyproject.toml), [`uv.lock`](../uv.lock), and [`uv-check-output.txt`](uv-check-output.txt).

### LG4 — Database deployment shapes

Explain the difference between embedded and client/server databases using a measurement rather than an unsupported assumption.

**Evidence:** [Task 6](#task-6), especially the local database size, row count, and workload description.

### LG5 — Parameterized SQL

Load real rows into SQLite and query them from Python using bound parameters.

**Evidence:** [`load_telemetry.py`](load_telemetry.py) and [`query_telemetry.py`](query_telemetry.py).

### LG6 — Verify AI

Run an LLM-generated query and inspect its correctness and query plan before trusting it.

**Evidence:** [Task 7](#task-7) and [`ai-verification.md`](ai-verification.md).

## How the class works

Learning goals are the contract; tasks are ways to demonstrate them. The work is challenge- and project-based, built in a portfolio, and reviewed through continuing feedback. AI tools may help draft SQL or explain errors, but each suggestion must be executed and checked. Pod formation, peer review, instructor access, and reflection on actual class interactions are personal course activities and must be recorded truthfully.

## Task solutions

<a id="task-1"></a>
### Task 1 — Portfolio and story seed

**Status:** The module's learning goals and a story seed are documented. This repository is already an existing portfolio repository; it was not created from the course template for this exercise. Add a personal background/expectations paragraph, confirm instructor access, and add the real Task Pod names/portfolio links before treating those parts as complete.

The starter persona is fictional **Kai Lehmann**, maintenance lead at Wittkamp Zerspanung GmbH. His problem, decision, first query, data source, and motivation are in [`story-seed.md`](story-seed.md). The repo-level overview is [`../README.md`](../README.md).

The repository [`../.gitignore`](../.gitignore) excludes database files, virtual environments, bytecode, and local secrets. Existing already-tracked files are not retroactively hidden by ignore rules; do not add new generated database files to Git.

<a id="task-2"></a>
### Task 2 — Git, Markdown, and pod collaboration

This page links to the module scripts, the root portfolio, and the reflection. Once the actual pod is formed:

1. Add each pod mate's portfolio link and a short, accurate description of their contribution.
2. Record who implemented, reviewed, and explained each task; rotate those roles.
3. Keep changes in small commits with messages that describe the work.

**Still needs personal evidence:** pod member names and links, peer review, and a record of the contributions made together. These cannot be inferred from this repository.

<a id="task-3"></a>
### Task 3 — Reproducible Python toolchain

The repository pins Python **3.14** in [`.python-version`](../.python-version), and [`pyproject.toml`](../pyproject.toml) plus [`uv.lock`](../uv.lock) define the environment. The environment check was run with `uv run uv-check.py`; its output is in [`uv-check-output.txt`](uv-check-output.txt).

Verified in the current environment:

| Component | Version |
|---|---:|
| Python | 3.14.0 |
| SQLite library (Python) | 3.50.4 |
| SQLite shell | 3.53.4 |
| DuckDB | 2.0.0 |
| Datasette | 0.65.5 |
| sqlite-utils | 4.2.1 |
| Pydantic | 2.14.1 |
| SQLAlchemy | 2.1.6 |

Use `uv run python ...` so commands run in the locked project environment. The generated `.venv/` is ignored.

<a id="task-4"></a>
### Task 4 — SQLite shell tour

The shell commands are in [`shell-tour.commands`](shell-tour.commands). They create and query a small `reading` table, show `.tables` and `.schema`, time a query, capture a session to [`shell-tour.txt`](shell-tour.txt), and dump the database schema and rows to [`tour.sql`](tour.sql).

The existing tracked `Module01/tour.db` is SQL text, not a SQLite database. To avoid overwriting it, this tour uses the ignored local file `shell-tour.sqlite3`. The most useful dot-command in this exercise is `.schema`: it makes the table definition inspectable without leaving the shell.

<a id="task-5"></a>
### Task 5 — SQL Island

[`sql-island.md`](sql-island.md) is a concept-check worksheet covering tables, rows, columns, queries, and common SQL patterns.

**Still needs personal evidence:** play the game, replace the marked draft prompts with what you actually used or found confusing, and save a progress screenshot in `pictures/`. The worksheet does not claim that gameplay took place.

<a id="task-6"></a>
### Task 6 — Generate, load, and query telemetry

The fixed-seed generator [`generate_telemetry.py`](generate_telemetry.py) produces two days of readings for three machines. Rebuild and query the database with:

```powershell
uv run python Module01\generate_telemetry.py
uv run python Module01\load_telemetry.py
uv run python Module01\query_telemetry.py
```

The loader recreates the `readings` table and inserts rows with bound values. The SQL is also available in [`queries.sql`](queries.sql).

**Measured dataset:** 172,800 rows total (57,600 per machine), with a 10,526,720-byte SQLite file. The 2.0 mm/s threshold query found 11,714 readings above the alarm. The peak vibrations were 2.398 (`cnc-01`), 3.168 (`cnc-02`), and 2.550 (`cnc-03`). Timings and full output are recorded in [`query-results.txt`](query-results.txt). Because this small, single-node dataset is queried by a local dashboard and report, SQLite needs no separately operated database server; a cloud deployment would add storage, compute, network, and operations costs paid by whoever runs it, with the exact amount depending on the provider and service.

<a id="task-7"></a>
### Task 7 — Verify an AI-generated query

The exact prompt, candidate SQL, corrected boundary, and verification paragraph are in [`ai-verification.md`](ai-verification.md). The candidate groups by machine and sorts by average spindle load, but an hour-only filter includes readings exactly at 18:00:00. The tested correction uses `time(ts) > '18:00:00'`. The candidate plan and both measured results are in [`ai-query-plan.txt`](ai-query-plan.txt).

The query plan should be read as a measurement of the actual query and schema. With no index on the time expression, a table scan is expected. The deliberately incorrect `LIKE '%18%'` condition is not equivalent to selecting records at or after 18:00 because it searches anywhere in the timestamp text.

<a id="task-8"></a>
### Task 8 — Publish data with Datasette

Run Datasette locally from the repository root:

```powershell
uv run datasette Module01\telemetry.sqlite3 --host 127.0.0.1 --port 8001
```

Browse the table at `http://127.0.0.1:8001/telemetry/readings` and export a filtered view from the table page. The tested single-row URL is `http://127.0.0.1:8001/telemetry/readings/2`. A five-row CSV export for `cnc-02` is saved as [`datasette-cnc02-sample.csv`](datasette-cnc02-sample.csv). [`datasette.md`](datasette.md) records the tested table, filtered, and query URLs. A table screenshot was captured during verification; save it in `pictures/` if it is needed as a repository file.

<a id="task-9"></a>
### Task 9 — SQLite shell power moves

[`shell-power.md`](shell-power.md) and [`shell-power.commands`](shell-power.commands) record commands for importing CSV, changing output formats, saving query output, making a backup, compacting a copy, and attaching another database. The CSV import loaded 172,800 rows. The two-record JSON export is saved in [`result.json`](result.json); the output-format comparison is captured in [`shell-power-output.txt`](shell-power-output.txt). The demo backup and compacted copies are each 8,192 bytes. Use the `shell-tour.sqlite3` demo database for destructive shell operations rather than the telemetry database.

<a id="task-10"></a>
### Task 10 — Datasette filters and JSON API

[`datasette.md`](datasette.md) includes tested filtered-table, facet, and query-as-JSON URLs. In Datasette 0.65.5, the database JSON endpoint (`/telemetry.json?sql=...`) is the tested SQL API; the workbook's `/telemetry/-/query.json` example is not a valid route in this installed version. These endpoints are available while the local Datasette process is running. Stop the local server when finished; do not expose it on a public interface unless that is intentional.

<a id="task-11"></a>
### Task 11 — Datasette Lite and sqlite-utils

[`toolbox.md`](toolbox.md) compares SQLite's shell, Python's `sqlite3` module, and `sqlite-utils`. The `sqlite-utils` import and schema/row/search commands were run against the same CSV. Datasette Lite is optional and its exercise is documented, but loading this local database into the external browser app remains a manual step.

## Evidence checklist

- [x] Module learning goals and solution walkthrough.
- [x] `.gitignore` rules for local databases, secrets, environments, and bytecode.
- [x] Fixed-seed telemetry generator and Python SQLite loader.
- [x] Bound-parameter alarm query and recorded query output.
- [x] SQLite shell tour capture and SQL dump.
- [x] AI prompt, candidate query, and query-plan evidence.
- [x] SQLite shell JSON export and optional power-move results.
- [x] Datasette endpoint and tooling notes.
- [ ] Confirm the repo was created from the course template and add instructor access.
- [ ] Add actual Task Pod links and peer-review evidence.
- [ ] Play SQL Island, personalize the worksheet, and capture progress.
- [ ] Capture optional Datasette/Datasette Lite screenshots if desired.
- [ ] Write the reflection from actual class experience in [`../Reflections/ref01.md`](../Reflections/ref01.md).

## Reflection

Complete [`../Reflections/ref01.md`](../Reflections/ref01.md) using the supplied prompts. In particular, describe how any AI-generated SQL was verified and what actually happened during peer or instructor interactions.
