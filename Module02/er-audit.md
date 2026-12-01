# ER audit — maintenance schema

## What the legacy tables contain

| Intended entity | Legacy attributes | Intended key | Defect or inference |
|---|---|---|---|
| `Machine` | `machine_name`, `serial_no`, `site`, `installed` | `machine_name` in the old design; repaired schema uses `machine_id` and a unique `serial_no` | No key or uniqueness constraint exists; `installed` is free text. `serial_no` is the natural key candidate. |
| `Part` | `part_no`, `description`, `unit_price` | `part_no` natural key | It is neither primary nor unique; the sample duplicates `P-1003`. Price is text. |
| `MaintenanceJob` | `job_id`, `machine_name`, `technician`, `done_on`, `parts_used` | `job_id` surrogate key | It has no declared key or foreign keys; machine and technician are stored as text. |
| `Technician` | Only the `maint_job.technician` values | No key in the legacy design; repaired schema uses `technician_id` | A repeated name hints at an entity, but names are not guaranteed unique. |
| `JobPart` | Implied by `maint_job.parts_used` | Composite (`job_id`, `part_no`) key | The many-to-many association is hidden in a comma-separated scalar rather than a junction table. |

`Nameplate` is not a separate legacy table. The machine row contains a serial number, but the stated one-to-one nameplate requirement is not modeled as an independently enforceable relationship.

## Reconstructed maintenance ER model

```mermaid
erDiagram
    MACHINE ||--o{ MAINTENANCE_JOB : has
    TECHNICIAN ||--o{ MAINTENANCE_JOB : performs
    MAINTENANCE_JOB ||--o{ JOB_PART : consumes
    PART ||--o{ JOB_PART : appears_in

    MACHINE {
        int machine_id PK
        string serial_no UK
        string site
        date installed
    }
    TECHNICIAN {
        int technician_id PK
        string name
    }
    MAINTENANCE_JOB {
        int job_id PK
        int machine_id FK
        int technician_id FK
        date done_on
    }
    PART {
        string part_no PK
        string description
        decimal unit_price
    }
    JOB_PART {
        int job_id PK, FK
        string part_no PK, FK
    }
```

The corrected model gives every maintenance job one machine and one technician. A job may use zero or more parts; each part may appear on zero or more jobs. The `JOB_PART` junction gives the many-to-many relation a proper key and two foreign keys.

## Cardinality: what is stored and what is hidden

The exact row counts are in [`integrity-results.md`](integrity-results.md), generated from [`legacy-schema.sql`](legacy-schema.sql) and [`legacy-audit.sql`](legacy-audit.sql).

- **1:1:** Not modeled as a relationship. A serial number is an attribute on `machine`; there is no separate nameplate record, unique constraint, or one-to-one foreign key.
- **1:n:** Machine-to-job and technician-to-job patterns are visible in repeated text values, but are not declared or protected by foreign keys. A machine or technician can appear on many jobs.
- **m:n:** Job-to-part is hidden in `parts_used`. One job contains two comma-separated part numbers, and joining that column directly to `part_no` loses the multi-part job.

The sample has four machine rows, four jobs, four part rows but only three distinct part numbers, and one orphan job. A count demonstrates the observed data, not a guarantee about future rows; constraints must enforce the intended rules.

## Four word-to-sketch examples (Task B)

### 1. One machine and exactly one nameplate

The diagram treats the nameplate as a dependent entity because the description gives it its own attributes and lifecycle. Make `NAMEPLATE.machine_id` a primary/foreign key: each nameplate then belongs to exactly one machine, and no machine can have more than one nameplate. That alone cannot force every machine to have a nameplate; exact participation needs a deferred/application rule or storing the nameplate attributes directly on `MACHINE`.

```mermaid
erDiagram
    MACHINE ||--|| NAMEPLATE : has
    MACHINE {
        int machine_id PK
    }
    NAMEPLATE {
        int machine_id PK, FK
        string serial_no UK
        string manufacturer
    }
```

If a nameplate is never queried or managed independently, `serial_no` and `manufacturer` could instead be machine attributes; that is a requirements decision, not a cardinality fact.

### 2. One machine and many sensors

The foreign key belongs on the many side, `SENSOR.machine_id`.

```mermaid
erDiagram
    MACHINE ||--o{ SENSOR : carries
    MACHINE {
        int machine_id PK
    }
    SENSOR {
        int sensor_id PK
        int machine_id FK
        string sensor_type
    }
```

### 3. Work orders and parts (many-to-many)

The junction table is `WORK_ORDER_PART`; its composite primary key prevents a part from being listed twice on one order.

```mermaid
erDiagram
    WORK_ORDER ||--o{ WORK_ORDER_PART : contains
    PART ||--o{ WORK_ORDER_PART : is_used_on
    WORK_ORDER {
        int order_id PK
    }
    PART {
        string part_no PK
    }
    WORK_ORDER_PART {
        int order_id PK, FK
        string part_no PK, FK
    }
```

The executable table definition, sample inserts, and counts are in [`erd-examples.sql`](erd-examples.sql). The count shows order 1 has two distinct parts, while `P-1001` is used on two orders.

### 4. A maintenance job, machine, and technician

`MaintenanceJob` is an entity, not just a relationship: it has its own identifier, date, and lifecycle, and participates in the parts association. `Technician` is an entity because jobs refer to people and a name is an attribute, not a safe identifier.

```mermaid
erDiagram
    MACHINE ||--o{ MAINTENANCE_JOB : receives
    TECHNICIAN ||--o{ MAINTENANCE_JOB : performs
    MACHINE {
        int machine_id PK
    }
    TECHNICIAN {
        int technician_id PK
        string name
    }
    MAINTENANCE_JOB {
        int job_id PK
        int machine_id FK
        int technician_id FK
        date done_on
    }
```

## Requirements the legacy schema forgot

Before migration, the business owner must decide:

1. Is a machine identified by a stable internal ID, a serial number, or both? Is serial number globally unique?
2. Are technician names unique? If not, what employee/badge identifier distinguishes people with the same name?
3. Can a maintenance job exist before its machine or technician is known?
4. Can a job use the same part more than once? If quantity matters, `job_part` needs a `quantity` attribute.
5. Are zero/negative part prices valid? What currency and rounding policy apply?
6. Are maintenance dates calendar dates or timestamps with time zone?
7. Can a machine have multiple nameplates over its life, for example after replacement?
8. What does an unknown or retired machine mean, and how should its historical jobs be retained?

## What belongs in the model versus the database

- **Pydantic/application contract:** parse `installed` and `done_on` as actual dates; require the `SN-` serial prefix; validate non-empty names/descriptions and positive, two-decimal prices before accepting an input payload. These checks produce useful errors near the application boundary.
- **Database contract:** enforce primary keys, unique machine serials, positive stored prices, non-null required values, the machine/technician foreign keys, and the composite `job_part` key. These rules protect the data even when it is written by another program or a direct SQL session.
- **SQLite connection setup:** execute `PRAGMA foreign_keys=ON` for each connection; the DDL alone does not turn enforcement on for every SQLite connection.

The boundary is not absolute: both layers may validate important rules, but only the database can reliably coordinate uniqueness and referential integrity across concurrent writers.

## CREATE TABLE and COUNT proof

Run the many-to-many example from the repository root:

```powershell
sqlite3 Module02\erd-examples.db ".read Module02/erd-examples.sql"
```

Expected counts: order 1 has 2 parts, order 2 has 1; `P-1001` appears on 2 orders and `P-1002` on 1. The composite key also rejects inserting the same part twice for one order.
