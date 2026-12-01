# Optional six-join results

The normalized query joins job, machine, site dimension, job-part, part, and vendor. The report table prejoins those same attributes. Both produce the same grouped report:

| Check | Groups | Total cost |
|---|---:|---:|
| Normalized | 3,500 | 722,610.0 |
| Denormalized | 3,500 | 722,610.0 |
| Normalized-only groups | 0 | — |
| Denormalized-only groups | 0 | — |

The two directional `EXCEPT` checks compare the complete grouped rows, not just totals. Reproduce with `sqlite3 Module05\studio.db ".read Module05\optional-six-join.sql"`. Exact output: [`optional-six-join-results.txt`](optional-six-join-results.txt).
