# Module 4 integrity notes

## References consulted

- SQLite, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html).
- SQLite, [STRICT Tables](https://www.sqlite.org/stricttables.html).
- SQLite, [Generated Columns](https://www.sqlite.org/gencol.html).
- SQLite, [CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html).
- SQLite, [UPSERT](https://www.sqlite.org/lang_upsert.html).
- SQLite, [`PRAGMA query_only`](https://www.sqlite.org/pragma.html#pragma_query_only).

## Three integrity layers

- **Entity integrity:** primary keys identify a row; `NOT NULL` and `UNIQUE` prevent incomplete or duplicate identities. The sample rejects a repeated `(machine_id, metric)` pair.
- **Referential integrity:** the `reading.sensor_id` foreign key points to an existing sensor. It is enforced only on a connection with `PRAGMA foreign_keys = ON`.
- **Semantic/domain integrity:** `CHECK` restricts metric names, plausible numeric ranges, and positive intervals; `STRICT` rejects values that cannot be losslessly stored using the declared SQLite type.

The acceptance run confirms the distinction: the unconstrained table stores `9000`, the text value `'hot'` in its `REAL`-affinity column, and an unknown metric. The constrained schema rejects each for a different reason. Full engine errors are in [`acceptance-results.txt`](acceptance-results.txt).

## Verified edge cases

- A SQL `CHECK` rejects a value only when its expression is false. If the expression evaluates to `NULL`, the row passes. `NOT NULL` is a separate constraint and rejects a null input.
- A value inside a broad numeric range can still be plausible but wrong: a temperature of 100 °C may be mistyped or caused by a faulty sensor. `STRICT` checks storage type, not calibration or truth. A tighter domain or a threshold alarm can encode additional policy.
- A `CHECK` cannot enforce a foreign-table relationship; a foreign key does that. Cross-row uniqueness belongs in a `UNIQUE` constraint/index rather than a row-local `CHECK`.
- `energy_j = value * interval_s` assumes `value` means watts. With the provided temperature/vibration/spindle-load metric set, its name is only demonstrative; a production energy measure needs an appropriate power metric and unit contract.
- `PRAGMA foreign_keys` is connection-local. A fresh Python connection reported `0` and accepted an orphan child; the acceptance demo enables it on a separate connection and the invalid `sensor_id=99` reading fails. Each independent Python/CLI writer must enable it or an orphan can be accepted despite the declared key.
- The ingestion UPSERT includes a `WHERE` clause that skips identical replays. The audit trigger also checks `OLD.value IS NOT NEW.value`; together these avoid logging a change that did not occur. Separate guard triggers reject updates/deletes of existing audit rows, making the trail append-only through normal SQL writes.
- SQLite file permissions protect the whole file, not individual rows or tenants. `mode=ro`, `query_only`, and a view reduce accidental writes, but they do not create server roles.

## Verified concept checks

**Can a `CHECK` enforce referential integrity?** No. A `CHECK` evaluates a row expression; SQLite foreign keys enforce whether the referenced parent exists. The invalid `sensor_id=99` insert fails with `FOREIGN KEY constraint failed` when enforcement is enabled.

**What does a `CHECK` do with `NULL`?** A `CHECK` result of `NULL` is not false, so it passes. The standalone sample accepted one null; a separate `NOT NULL` rejected one with `NOT NULL constraint failed`.

**Why keep an alarm `AFTER INSERT`?** The shop's policy is to keep valid telemetry and record an alarm, not reject the reading. The stretcher demonstrates that a `BEFORE` trigger with `RAISE(ABORT, ...)` changes the contract by dropping the high reading.

## Pod and sharing record

**Not yet completed:** add actual pod member contributions, the surprising unconstrained insert, the neighbouring pod's hardest constraint, and any question shared with `#sql-questions` after the discussion. No peer activity is inferred from the runnable examples.
