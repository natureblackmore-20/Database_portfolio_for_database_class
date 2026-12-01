# SQLite shell power moves

The commands in [`shell-power.commands`](shell-power.commands) use the demo database `Module01/shell-tour.sqlite3`; its contents can be rebuilt with `shell-tour.commands`. Do not run destructive maintenance commands against the telemetry database.

## Import a CSV and inspect schema

```text
.mode csv
.import --skip 1 Module01/telemetry.csv readings
.schema readings
```

The demo table has a different schema, so import into a fresh database if using these exact columns.

## Save and replay SQL

```powershell
sqlite3 Module01\telemetry.sqlite3 ".read Module01\queries.sql"
```

Alternatively, open the telemetry database in the shell and use `.read Module01/queries.sql`.

## Change result formats

The demo command file demonstrates `.mode box`, `.mode json`, `.mode markdown`, and `.mode insert`. It writes the JSON result to [`result.json`](result.json), then restores output with `.output stdout`. The captured table-format output is in [`shell-power-output.txt`](shell-power-output.txt).

## Back up and compact

The demo command file creates `backup.sqlite3`, compacts a copy into `compact.sqlite3`, and attaches the demo database.

Compare the two file sizes. `VACUUM` writes a compact copy; the size difference depends on free pages and database layout.

On the three-row demo, both backup and compacted copies were 8,192 bytes. Their equal sizes are expected because this small database had no meaningful free-page overhead to remove.

## Attach another database

```sql
ATTACH 'Module01/shell-tour.sqlite3' AS demo;
SELECT * FROM demo.reading;
DETACH demo;
```

The `.backup`, `.once`, `.mode`, and `.read` lines are SQLite shell dot-commands; they are not SQL statements.
