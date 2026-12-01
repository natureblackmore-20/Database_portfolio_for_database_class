# Trigger cost benchmark

The benchmark runs three alternating 10,000-row batches per condition against an in-memory database using Python's SQLite runtime 3.50.4.

| Condition | Median | Alarm rows per run |
|---|---:|---:|
| `trg_vib_alarm` absent | 17.483 ms | 0 |
| `trg_vib_alarm` enabled | 59.622 ms | 10,000 |

With the trigger enabled, each `vib_rms` reading at 2.7 mm/s creates an alarm. The measured 241% overhead therefore includes both trigger evaluation and writing 10,000 alarm rows; it is not just the cost of the `WHEN` expression. The in-memory setup excludes durable-file synchronization and is a comparison, not a production ingest estimate. Individual runs were 16.325/20.389/17.483 ms without the trigger and 79.628/52.545/59.622 ms with it. Raw output is in [`trigger-benchmark-output.txt`](trigger-benchmark-output.txt).
