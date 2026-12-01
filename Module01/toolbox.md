# Datasette Lite and sqlite-utils

## Datasette Lite

Open [Datasette Lite](https://lite.datasette.io/) in a browser and load a local SQLite database or a CSV URL. Run a query such as:

```sql
SELECT machine, COUNT(*) AS n
FROM readings
GROUP BY machine
ORDER BY machine;
```

Add a screenshot from your own browser session to `pictures/` if you complete this optional exercise.

## sqlite-utils

Run from the repository root:

```powershell
uv run sqlite-utils insert Module01\utils-demo.sqlite3 readings Module01\telemetry.csv --csv
uv run sqlite-utils schema Module01\utils-demo.sqlite3
uv run sqlite-utils rows Module01\utils-demo.sqlite3 readings --limit 5 --csv
uv run sqlite-utils enable-fts Module01\utils-demo.sqlite3 readings machine
uv run sqlite-utils search Module01\utils-demo.sqlite3 readings cnc --limit 5
```

`sqlite-utils` detects CSV column types by default; `--detect-types` is not an option in the installed version. `utils-demo.sqlite3` is generated locally and ignored by Git.

The verified import contains 172,800 rows. The schema command reports `ts` and `machine` as text and the three measurements as real values. The bounded row export shows the first three readings; after enabling full-text search on `machine`, searching for `cnc` returns matching machine rows.

## Tool comparison

- **SQLite shell:** concise for direct SQL and database administration; dot-commands such as `.import` and `.dump` are convenient, but the shell must be installed.
- **Python `sqlite3`:** clearest when loading and validating data as part of a reproducible program; it is in the standard library and supports bound parameters.
- **`sqlite-utils`:** fewest keystrokes for common CSV imports, schema inspection, and exports; it is a separate command-line tool.

All three use SQLite. Choose based on whether the work is an interactive query, a repeatable application pipeline, or a quick data-import task.
