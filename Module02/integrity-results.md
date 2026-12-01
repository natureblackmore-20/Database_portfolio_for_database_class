# Integrity audit results

These results come from running [`legacy-schema.sql`](legacy-schema.sql), then [`legacy-audit.sql`](legacy-audit.sql), against the provided four-machine/four-job/four-part-row fixture.

## Summary measurements

| Measurement | Result |
|---|---:|
| Machine rows / distinct machine names | 4 / 4 |
| Maintenance jobs | 4 |
| Part rows / distinct part numbers | 4 / 3 |
| Jobs with multiple listed parts | 1 (`job_id` 1) |
| Declared foreign keys on `maint_job` | 0 |

## Five defects, proof, and production impact

### 1. Orphan maintenance job

The `LEFT JOIN` finds job 3 with `machine_name = 'cnc-05'`, which has no machine row.

**Production impact:** the work cannot be reliably assigned to a machine, site, maintenance history, or service-cost report.

### 2. Duplicate natural part number

`P-1003` appears twice (`copies = 2`).

**Production impact:** a join can double-count the coolant filter, inflating usage and potentially triggering duplicate purchasing or billing.

### 3. Text-valued price breaks numeric comparisons

`unit_price < '15'` returns only `P-1001` at `12.50`. Explicitly casting to numeric also returns the two `P-1003` rows at `9.90`; lexical text ordering silently omits them.

**Production impact:** invoices, reorder thresholds, and cost reports can omit cheaper parts or sort prices incorrectly.

### 4. Invalid installation date

The format check finds `RANDOM-NAME` with `installed = 'unknown'`.

**Production impact:** age-based maintenance schedules and warranty calculations cannot safely compare this value as a date.

The `GLOB` query verifies the expected text shape only; production validation must also reject impossible dates such as month 99.

### 5. Comma-separated many-to-many list

Job 1 stores `P-1001,P-1002`. An equality join matches jobs 2 and 3, but drops job 1 because the full comma-separated string equals neither part number. Duplicate `P-1003` also duplicates job 2 in the join.

**Production impact:** reports silently omit parts from multi-part jobs and can double-count other jobs.

## Other observed cardinalities

- Jobs by machine text: `cnc-01` has 2, `cnc-02` has 1, `cnc-05` has 1 orphan, and `cnc-03`/`RANDOM-NAME` have none.
- Jobs by technician text: `Beier` has 2, `Klaas` has 1, and `Werther` has 1.
- `parts_used` contains 2 values for job 1, 1 for jobs 2 and 3, and NULL for job 4.

The corrected contract in [`contract.py`](contract.py) addresses the structural defects; business decisions such as employee identifiers, quantities, and date semantics remain requirements to confirm.
