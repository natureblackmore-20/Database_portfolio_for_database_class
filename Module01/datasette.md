# Datasette notes

Run the local server from the repository root:

```powershell
uv run datasette Module01\telemetry.sqlite3 --host 127.0.0.1 --port 8001
```

With the server running, these URLs exercise table browsing, filtering, facets, and JSON:

- Table: `http://127.0.0.1:8001/telemetry/readings`
- Single row: `http://127.0.0.1:8001/telemetry/readings/2`
- Filter to one machine: `http://127.0.0.1:8001/telemetry/readings?machine=cnc-02`
- Facet the vibration column: `http://127.0.0.1:8001/telemetry/readings?_facet=vib_rms`
- Table JSON: `http://127.0.0.1:8001/telemetry/readings.json?_size=5`
- SQL query results as JSON: `http://127.0.0.1:8001/telemetry.json?sql=select%20machine%2C%20count%28%2A%29%20as%20n%20from%20readings%20group%20by%20machine`

The tested SQL API returned 57,600 rows per machine. Datasette 0.65.5 in this environment does not serve the workbook's `/telemetry/-/query` route; use the database `.json?sql=...` endpoint instead. The table route supports a downloadable CSV; a five-row `cnc-02` sample is saved as [`datasette-cnc02-sample.csv`](datasette-cnc02-sample.csv). A screenshot can be added to `pictures/`.

The listener is bound to `127.0.0.1`, so it is only reachable on this machine. Do not bind to `0.0.0.0` unless sharing on the local network is intentional.
