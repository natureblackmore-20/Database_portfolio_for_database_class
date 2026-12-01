# Module06a/json_read.py — run with:  uv run python Module06a/json_read.py
import json
from pathlib import Path

import duckdb

here = Path(__file__).parent
devices = [
    {"machine_id": "cnc-01", "vendor": "Siemens", "firmware": "4.2"},
    {"machine_id": "cnc-02", "vendor": "Fanuc", "firmware": "3.9"},
    {"machine_id": "cnc-03", "vendor": "Siemens", "firmware": "4.0"},
]
(here / "devices.json").write_text(
    json.dumps(devices, ensure_ascii=False), encoding="utf-8"
)

con = duckdb.connect()
devices_path = (here / "devices.json").as_posix().replace("'", "''")
parquet_path = (here / "report_history.parquet").as_posix().replace("'", "''")
try:
    rows = con.execute(
        f"""
        SELECT d.vendor, r.machine_id, ROUND(SUM(r.part_price), 2) AS cost
        FROM read_json_auto('{devices_path}') AS d
        JOIN read_parquet('{parquet_path}') AS r USING (machine_id)
        GROUP BY d.vendor, r.machine_id
        ORDER BY cost DESC
        """
    ).fetchall()
finally:
    con.close()

print(rows)