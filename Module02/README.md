# Module 2 — Data Contracts and Legacy Schema Audits

This module reconstructs an undocumented maintenance schema, proves integrity defects with SQL, and turns the corrected model into an executable Pydantic/SQLAlchemy contract.

## Table of Contents

- [Learning Goals](#learning-goals)
- [Study and pod work](#study-and-pod-work)
- [Task A — Pod study](#task-a--pod-study)
- [Task B — From words to sketches](#task-b--from-words-to-sketches)
- [Task C — Explain and share](#task-c--explain-and-share)
- [Legacy schema setup](#legacy-schema-setup)
- [Task 1 — Reconstruct the ER model](#task-1--reconstruct-the-er-model)
- [Task 2 — Prove integrity defects](#task-2--prove-integrity-defects)
- [Task 3 — Executable data contract](#task-3--executable-data-contract)
- [Task 4 — Inheritance stretcher](#task-4--inheritance-stretcher)
- [Task 5 — Mermaid ER lab](#task-5--mermaid-er-lab)
- [Evidence and remaining personal work](#evidence-and-remaining-personal-work)
- [Reflection](#reflection)

## Learning Goals

### LG1 — Reconstruct ER/EER models

Reconstruct entities, attributes, keys, relationships, and cardinalities from an undocumented SQL schema.

**Evidence:** [Task 1](#task-1--reconstruct-the-er-model), [`er-audit.md`](er-audit.md).

### LG2 — Prove integrity defects

Identify missing foreign keys, orphan rows, duplicate keys, redundant data, and normalization defects with queries.

**Evidence:** [Task 2](#task-2--prove-integrity-defects), [`integrity-results.md`](integrity-results.md).

### LG3 — Choose keys and model relationships

Distinguish entities from attributes and relationships, and justify natural and surrogate key choices.

**Evidence:** [Task B](#task-b--from-words-to-sketches), [`er-audit.md`](er-audit.md), and [`erd-examples.sql`](erd-examples.sql).

### LG4 — Build a code-first contract

Express the repaired schema using Pydantic validation and SQLAlchemy database constraints.

**Evidence:** [Task 3](#task-3--executable-data-contract), [`contract.py`](contract.py), and [`contract-ddl.sql`](contract-ddl.sql).

### LG5 — State missing business rules

Write the requirements that the legacy schema failed to encode.

**Evidence:** [Task 2](#task-2--prove-integrity-defects) and the requirements section of [`er-audit.md`](er-audit.md).

## Study and pod work

The study notes, references, concept checks, example ER sketches, and an AI-answer verification are collected in [`study-log.md`](study-log.md). Four word-to-model sketches and a runnable cardinality proof are in [`er-audit.md`](er-audit.md) and [`erd-examples.sql`](erd-examples.sql).

The existing Module 1 notes were preserved as [`module01-notes.md`](module01-notes.md); this README is the Module 2 landing page.

### Task A — Pod study

**Draft evidence:** [`study-log.md`](study-log.md) includes references and concepts, search topics, observations from the legacy data, and an example AI Q&A verified against SQL.

**Still personal:** add the references your pod actually used, its discussion notes, two selected sketches/screenshots, and any corrections after peer review. The starter notes do not claim a 30-minute pod session occurred.

### Task B — From words to sketches

The four examples cover one-to-one nameplates, one-to-many sensors, many-to-many work-order parts, and the entity/relationship distinction for maintenance jobs. See the Mermaid diagrams in [`er-audit.md`](er-audit.md). [`erd-examples.sql`](erd-examples.sql) creates the many-to-many junction schema; its verified counts are in [`erd-cardinality-output.txt`](erd-cardinality-output.txt).

### Task C — Explain and share

**Still personal:** add the actual neighbouring-pod discussion, agreed points, unresolved disagreements, and peer-pair image. Nothing has been posted to Discord or attributed to a pod.

## Legacy schema setup

The source dataset is reproducible and is kept as SQL rather than a checked-in database file. From the repository root, create the ignored local database and run the defect queries:

```powershell
sqlite3 Module02\legacy.db ".read Module02/legacy-schema.sql"
sqlite3 Module02\legacy.db ".read Module02/legacy-audit.sql"
```

`legacy.db` is generated locally and excluded by the root `.gitignore`.

### Task 1 — Reconstruct the ER model

[`er-audit.md`](er-audit.md) lists the observed entities and proposed keys, gives a corrected Mermaid ER model, and distinguishes what the legacy schema stores from what it only implies. The model-cardinality and comma-list queries are in [`legacy-audit.sql`](legacy-audit.sql); the measured results are summarized there as well as in [`integrity-results.md`](integrity-results.md).

### Task 2 — Prove integrity defects

[`legacy-audit.sql`](legacy-audit.sql) contains five defect checks and comparison queries. [`integrity-results.md`](integrity-results.md) records the returned rows and one production-impact statement for each defect; [`integrity-results.txt`](integrity-results.txt) is the captured SQLite output. The queries establish defects in this sample; they do not assume the whole database from its column names alone.

### Task 3 — Executable data contract

Run the Pydantic and SQLAlchemy contract:

```powershell
uv run python Module02\contract.py
```

[`contract.py`](contract.py) validates application data and defines database-side primary keys, unique constraints, typed prices/dates, foreign keys, and the `job_part` junction table. Its emitted schema is saved in [`contract-ddl.sql`](contract-ddl.sql). Validation of the serial prefix and enforcement of foreign-key, serial, and composite-key constraints were exercised. The decision about which rules belong in Pydantic versus SQLite is in [`er-audit.md`](er-audit.md).

### Task 4 — Inheritance stretcher

[`inheritance-models.sql`](inheritance-models.sql) shows single-table inheritance with a discriminator and joined subtype tables; both alternatives execute in SQLite. The selected design and trade-offs are explained in [`mermaid-lab.md`](mermaid-lab.md).

### Task 5 — Mermaid ER lab

[`mermaid-lab.md`](mermaid-lab.md) contains three original Mermaid examples (well-structured, unusual ternary association, and misleading fixed wheel count), a schema/diagram round-trip, and notes on cardinality and inheritance overuse. These are study examples, not screenshots of external diagrams; add external finds and attribution before sharing them.

## Evidence and remaining personal work

- [x] Reproducible legacy schema setup script.
- [x] ER entity/key/cardinality audit and four word-to-model diagrams.
- [x] Five integrity-defect checks with recorded outputs and impact notes.
- [x] Pydantic and SQLAlchemy contract plus generated DDL.
- [x] Both inheritance alternatives and a design choice.
- [x] Mermaid examples, schema round-trip notes, and cardinality/inheritance critique.
- [ ] Record the actual pod study, references used, two selected external sketches, and peer feedback.
- [ ] Complete the neighbouring-pod discussion and Discord share.
- [ ] Add actual class reflection to [`../Reflections/ref02.md`](../Reflections/ref02.md).

## Reflection

Complete [`../Reflections/ref02.md`](../Reflections/ref02.md) from your own study, peer discussion, and verification experience.
