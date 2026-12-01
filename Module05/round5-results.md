# Round 5 — Write and storage measurements

`round5.py` updated one machine row and then the report rows that repeat that machine's site. The Python SQLite binding does not expose the CLI build's `dbstat` virtual table, so the script uses the installed `sqlite3` CLI for page-level object totals. This keeps the measured storage source explicit.

| Object set | Bytes |
|---|---:|
| Normalized tables (`job`, `job_part`, `part`, `machine`) | 4,071,424 |
| Their primary/unique indexes | 4,096,000 |
| Normalized total | 8,167,424 |
| Report table | 11,091,968 |
| Report machine index | 2,990,080 |
| Report total | 14,082,048 |
| Flat table | 11,890,688 |
| Flat machine index | 2,990,080 |

The `cnc-02` site change touched 1 normalized machine row and 4,000 report rows. The whole `studio.db` file was 40,939,520 bytes at capture time; that includes all compared tables and indexes plus database page overhead, so it is not the sum of only one design. SQLite may retain free pages after a rebuild, so the file size can differ across repeated runs even when object page totals match.

Raw output: [`round5-results.txt`](round5-results.txt). Rerunning the lab can change page allocation and file size.
