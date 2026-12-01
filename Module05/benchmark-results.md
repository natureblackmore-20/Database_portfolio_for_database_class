# SQLite benchmark results

Captured with SQLite 3.50.4 on the generated 200,000-row data. The script checks exact grouped-result equality, warms each query, then alternates three timed executions.

| Path | Groups | Warm runs (ms) | Median |
|---|---:|---|---:|
| Normalized joins | 350 | 74.451, 90.044, 89.143 | 89.143 ms |
| Denormalized report | 350 | 108.661, 100.860, 91.963 | 100.860 ms |

The normalized plan scanned `job_part`, searched `job` by integer primary key and looked up machine and part by their unique indexes, then used a temporary B-tree for grouping. The report plan scanned `report_jobpart` using `ix_report_machine` and also used a temporary B-tree. The report index did not make this full date-range aggregate faster in this run.

Exact CLI-style output: [`benchmark-results.txt`](benchmark-results.txt). Run again with `uv run python Module05\benchmark.py`; local timings can vary.
