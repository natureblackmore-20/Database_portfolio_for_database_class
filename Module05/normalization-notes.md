# Module 5 normalization notes

## Functional dependencies and candidate key

The five-row sample is an extract, not proof of every business rule. The following dependencies are reasonable domain assumptions for the exercise; the values in five rows only illustrate them:

| Dependency | Basis and caveat |
|---|---|
| `job_id → machine_id, technician, done_on` | A job is assigned to one machine, technician, and completion date. If teams of technicians are allowed, model that relationship separately. |
| `machine_id → site` | A machine has one current site. A history of moves would need an effective-dated location relation. |
| `part_no → part_price` | A catalog part has one current price. Historical job costing should store the price at the time of use or a price version. |
| `(job_id, part_no) → all row attributes` | Candidate key if a part occurs at most once per job. If repeated uses or quantities are meaningful, include a line number or quantity in the key/model. |
| `job_id → site` | Transitive through `job_id → machine_id` and `machine_id → site`; site belongs with machine in 3NF. |

The sample happens to show `Gütersloh` for all three jobs, so it cannot establish a relationship between `machine_id` and `site` on its own. The generator assigns `cnc-01` to Bielefeld and the other 49 machines to Gütersloh; that rule is part of this synthetic dataset.

## Two ER views

The flat table puts job, machine, part, and site facts into one relation:

```mermaid
erDiagram
    FLAT_JOBPART {
        int job_id PK
        string machine_id
        string site
        string technician
        string part_no PK
        string part_price
        date done_on
    }
```

In the normalized model, the job-part association carries only the keys:

```mermaid
erDiagram
    MACHINE ||--o{ JOB : assigned_to
    JOB ||--|{ JOB_PART : contains
    PART ||--o{ JOB_PART : used_on
    MACHINE {
        string machine_id PK
        string site
    }
    JOB {
        int job_id PK
        string machine_id FK
        string technician
        date done_on
    }
    PART {
        string part_no PK
        real part_price
    }
    JOB_PART {
        int job_id PK, FK
        string part_no PK, FK
    }
```

The `JOB_PART` composite key represents the assumed one-row-per-part-per-job rule. The DDL makes both foreign-key columns `NOT NULL`, and the build enables foreign-key enforcement before inserting.

## Normal forms

- **1NF:** each row stores one job/part pair; there are no lists or repeating part columns.
- **2NF:** `part_no → part_price` is a partial dependency on part of `(job_id, part_no)`. Moving the catalog price to `part` removes duplicate prices and price-update drift.
- **3NF:** `machine_id → site` is a non-key dependency carried through `job_id`. Moving `site` into `machine` prevents a machine relocation from requiring edits to every job.

The reproducible SQL and row-count checks are in [`setup.sql`](setup.sql); the measured five-row anomalies are in [`anomaly-results.txt`](anomaly-results.txt).

## Benchmark observations

SQLite warm-cache plans and medians are captured in [`benchmark-results.md`](benchmark-results.md). The machine-count update and object sizes are in [`round5-results.md`](round5-results.md). Repeatedly copying `site`, `technician`, and price removes lookup joins for the dashboard but expands storage and requires synchronized writes.

## Curiosities collected

- `CROSS JOIN` multiplies 20,000 jobs by 10 part rows to produce 200,000 facts.
- `printf('%.2f', ...)` makes a text price in the flat table; the normalized part table casts it to a numeric type.
- `part` has 10 rows, not 40, because the generator's `k` CTE runs only from 1 through 10, even though its formula can name 40 parts.
- In the original sample, a permissive flat table accepts a `NULL` job id for a “new part.” That is not a valid job-part fact; it reveals that the unconstrained DDL cannot represent the intended rule safely.
- A `SCAN ... USING INDEX` may be slower than a table scan when it walks the whole index and then fetches table rows.

## Exchanges and personal notes

The technical curiosities above are prepared from the runnable exercise. **Still personal:** add the neighbouring pod's answers to the seven exchange questions, any disagreements about FDs, and any curiosities actually shared. No peer discussion is claimed here.
