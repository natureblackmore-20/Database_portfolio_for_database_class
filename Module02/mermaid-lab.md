# Mermaid ER lab

These three diagrams are original redraws for discussion, based on the concepts in the [ER model reference](https://en.wikipedia.org/wiki/Entity%E2%80%93relationship_model) and [Mermaid ER syntax](https://mermaid.js.org/syntax/entityRelationshipDiagram.html). They are not screenshots or claims of external finds.

## 1. Good: normalized maintenance jobs and parts

The job/part association has its own entity, so both sides can have many relationships while each pair remains unique.

```mermaid
erDiagram
    MACHINE ||--o{ MAINTENANCE_JOB : receives
    TECHNICIAN ||--o{ MAINTENANCE_JOB : performs
    MAINTENANCE_JOB ||--o{ JOB_PART : uses
    PART ||--o{ JOB_PART : included_in
```

## 2. Strange but useful: ternary supply represented as an associative entity

A supplier provides a part to a site. The quantity and delivery date describe the combination, not just one pair of entities. `SUPPLY` makes that association explicit in a relational model.

```mermaid
erDiagram
    SUPPLIER ||--o{ SUPPLY : provides
    PART ||--o{ SUPPLY : supplied_as
    SITE ||--o{ SUPPLY : delivered_to
    SUPPLY {
        int supplier_id PK, FK
        string part_no PK, FK
        int site_id PK, FK
        int quantity
        date delivery_date
    }
```

## 3. Misleading: “a car has exactly four wheels”

The fixed number four is usually a business rule or a property of a particular configuration, not a generic ER cardinality. A spare wheel, trailer, six-wheel vehicle, or wheel replacement makes “exactly four” an unsafe schema assumption.

```mermaid
erDiagram
    VEHICLE ||--o{ WHEEL : has
    VEHICLE {
        int vehicle_id PK
        string vehicle_type
    }
    WHEEL {
        int wheel_id PK
        int vehicle_id FK
        string position
    }
```

If a specific vehicle type must have four active wheel positions, enforce that as a domain rule or validated count, not by drawing a 1:4 relation. A `CHECK` can validate a row's local values, but a cross-row count generally needs application logic or a trigger.

## Schema → diagram → schema round-trip

The keys and foreign keys in [`contract.py`](contract.py) imply the corrected maintenance diagram in [`er-audit.md`](er-audit.md). The diagram alone does not determine every SQL constraint: unique serial numbers, positive price, and date validity require explicit constraints or application validation. The code-first schema declares the actual constraints; after building it, inspect `contract-ddl.sql` and compare every FK and primary key with the Mermaid relationships.

For the reverse direction, the work-order/part diagram uses `work_order_part` as a junction with composite key `(order_id, part_no)`. [`erd-examples.sql`](erd-examples.sql) creates that schema, inserts example rows, and counts associations. The row counts verify the example cardinalities; the FKs and composite key enforce allowed references and uniqueness. This is a verified assistant-generated example, not a claim that an external LLM or a separate browser tool performed a round-trip.

## Cardinality and inheritance overuse

Use the common `1:1`, `1:n`, and `m:n` relationship shapes to describe how entity instances relate. “Exactly four wheels” is normally a business constraint, since real vehicles can have different configurations. Use a fixed N only when the domain definition truly excludes spares, optional items, and variants and the database can enforce it.

Mermaid `erDiagram` does not express EER inheritance. A `classDiagram` can sketch a generalization:

```mermaid
classDiagram
    Vehicle <|-- Car
    Vehicle <|-- Truck
    Vehicle : +int vehicle_id
    Car : +int passenger_capacity
    Truck : +int payload_kg
```

Inheritance can be needless complexity when a type discriminator and a few optional fields are enough. It can also explode when overlapping roles (for example, one person is both a customer and employee) are forced into exclusive subtypes. Use explicit subtype tables when subtype attributes and constraints are substantial; use a discriminator when types are simple and mutually exclusive. The alternatives for CNC mills and injection molders are in [`inheritance-models.sql`](inheritance-models.sql).

**Design choice for this sample:** ship the single-table discriminator model while there are only two mutually exclusive machine types and one type-specific field each. Its `CHECK` constraint enforces a complete, disjoint choice. If each subtype grows many required attributes or independent lifecycle rules, migrate to joined subtype tables and enforce disjointness/coverage with database triggers or application validation.

## Sharing

The three diagrams above are ready for discussion, but no external diagram has been posted to Discord. After the pod review, select one diagram, add its source/credit, and post it with the agreed one-sentence explanation.
