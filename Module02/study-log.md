# Study log — Data Contracts and Legacy Schemas

> Preparation notes assembled from the linked references and the provided fixture. Add what you actually read, searched, and discussed with your Task Pod; these notes do not claim a group session or peer review.

## References and concepts

| Reference | Concept to take from it |
|---|---|
| [Entity–relationship model](https://en.wikipedia.org/wiki/Entity%E2%80%93relationship_model) | Entities have attributes; relationships have cardinalities. A many-to-many relation needs an associative/junction entity in a relational implementation. |
| [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html) | SQLite foreign-key enforcement is disabled by default unless enabled for each connection with `PRAGMA foreign_keys=ON`. |
| [Mermaid ER diagram syntax](https://mermaid.js.org/syntax/entityRelationshipDiagram.html) | `erDiagram` draws entities and endpoint cardinalities; it does not express all EER inheritance semantics. |
| [Pydantic validators](https://docs.pydantic.dev/latest/concepts/validators/) | Application input can be parsed and checked with typed fields and field validators. |
| [SQLAlchemy constraints](https://docs.sqlalchemy.org/en/20/core/constraints.html) | Primary keys, unique constraints, checks, and foreign keys can be declared as database-level schema objects. |

**Concept I can explain:** an entity has an identifier and attributes, while a relationship says how instances connect. A string such as `P-1001,P-1002` is not a relational relationship: the database cannot enforce either part reference or a per-part row without parsing the string.

## Search questions and findings

These are useful search prompts to verify during the pod study; record the actual search/source you use:

- Why are SQLite foreign keys off by default? See the SQLite foreign-key documentation and test `PRAGMA foreign_keys`.
- How does a composite primary key prevent duplicate pairs? See the `job_part` DDL and try inserting `(1, 'P-1001')` twice.
- Why can `unit_price < '15'` be wrong when `unit_price` is `TEXT`? Compare it with `CAST(unit_price AS NUMERIC) < 15` on the fixture.
- Can a `GLOB` date-shape check prove a real calendar date? No: it checks formatting, not the validity of month/day values.

## Notable findings from the fixture

- `P-1003` is duplicated; a join can amplify the duplication.
- `cnc-05` is an orphan job because no matching machine exists.
- Job 1's list is invisible to an equality join on `part_no`.
- A natural-looking identifier is not a key until uniqueness and nullability are enforced.
- A surrogate key does not remove the need to keep a real-world serial number unique.

## Example LLM Q&A and verification

**Prompt:** “Given these tables, what relationship does `maint_job.parts_used` represent, and how would I prove it?”

**Answer summary:** It appears to encode a many-to-many relation between maintenance jobs and parts. The column contains multiple part identifiers in one scalar value, so the schema cannot enforce a foreign key for each list member. A junction table with `(job_id, part_no)` as a composite key represents the relation.

**Verification:** job 1 contains two comma-separated part numbers. The naive equality join drops job 1, and the duplicate `P-1003` causes job 2 to appear twice. See [`integrity-results.md`](integrity-results.md) and [`legacy-audit.sql`](legacy-audit.sql). This is an example answer, not a record of an external LLM session.

## Two candidate sketches to discuss

The strongest candidates for a checkpoint redraw are:

1. The corrected maintenance model in [`er-audit.md`](er-audit.md): it makes the job/part junction explicit and distinguishes `Technician` from a technician-name attribute.
2. The ternary supply example in [`mermaid-lab.md`](mermaid-lab.md): it shows why an association itself can have attributes such as quantity and date.

These are original study redraws based on the cited concepts, not screenshots of diagrams found online. Choose and credit two external examples with your pod before claiming the “best found” activity complete.

## Agreed learning (pod discussion)

**Complete after Task C.** Add 3–5 statements that every member of the pod-pair actually agrees with, any unresolved disagreement, and the image shared in Discord. Do not treat the example findings above as a group agreement.

## Peer-study record

- Task Pod members and portfolio links: fill in the actual group.
- Neighbouring pod: fill in after the discussion.
- Source/sketch screenshots or credited redraws: add to [`pictures/`](pictures/) after selecting them.
- Questions for the instructor: add unresolved requirements or modeling decisions.
