.headers on
.mode column

SELECT 'Rows and distinct keys' AS audit;
SELECT
    (SELECT COUNT(*) FROM machine) AS machine_rows,
    (SELECT COUNT(DISTINCT machine_name) FROM machine) AS distinct_machine_names,
    (SELECT COUNT(*) FROM part) AS part_rows,
    (SELECT COUNT(DISTINCT part_no) FROM part) AS distinct_part_numbers,
    (SELECT COUNT(*) FROM maint_job) AS job_rows;

SELECT 'Machine-to-job and technician-to-job cardinality evidence' AS audit;
SELECT machine_name, COUNT(*) AS jobs
FROM maint_job
GROUP BY machine_name
ORDER BY machine_name;
SELECT technician, COUNT(*) AS jobs
FROM maint_job
GROUP BY technician
ORDER BY technician;

SELECT 'Parts represented by each comma-separated job value' AS audit;
SELECT
    job_id,
    parts_used,
    CASE
        WHEN parts_used IS NULL OR trim(parts_used) = '' THEN 0
        ELSE LENGTH(parts_used) - LENGTH(REPLACE(parts_used, ',', '')) + 1
    END AS listed_parts
FROM maint_job
ORDER BY job_id;

SELECT 'Defect 1: orphan maintenance jobs' AS audit;
SELECT m.job_id, m.machine_name
FROM maint_job AS m
LEFT JOIN machine AS x ON m.machine_name = x.machine_name
WHERE x.rowid IS NULL;

SELECT 'Defect 2: duplicated natural part numbers' AS audit;
SELECT part_no, COUNT(*) AS copies
FROM part
GROUP BY part_no
HAVING COUNT(*) > 1;

SELECT 'Defect 3a: text comparison unit_price < text 15' AS audit;
SELECT part_no, unit_price
FROM part
WHERE unit_price < '15'
ORDER BY part_no;

SELECT 'Defect 3b: numeric comparison after explicit cast' AS audit;
SELECT part_no, unit_price
FROM part
WHERE CAST(unit_price AS NUMERIC) < 15
ORDER BY part_no;

SELECT 'Defect 4: installed values with invalid date shape' AS audit;
SELECT machine_name, installed
FROM machine
WHERE installed NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]';

SELECT 'Defect 5: naive equality join against a comma-separated list' AS audit;
SELECT j.job_id, j.parts_used, p.part_no, p.description
FROM maint_job AS j
JOIN part AS p ON p.part_no = j.parts_used
ORDER BY j.job_id, p.part_no;

SELECT 'Foreign keys declared on legacy maint_job' AS audit;
PRAGMA foreign_key_list(maint_job);
