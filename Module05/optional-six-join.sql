.bail on
.headers on
.mode column

DROP TABLE IF EXISTS vendor;
DROP TABLE IF EXISTS site_dim;

CREATE TABLE vendor (
    part_no TEXT PRIMARY KEY,
    vendor TEXT NOT NULL,
    country TEXT NOT NULL
) STRICT;

WITH numbered AS (
    SELECT part_no, row_number() OVER (ORDER BY part_no) AS rn
    FROM part
)
INSERT INTO vendor
SELECT part_no, 'vendor-' || rn,
       CASE rn % 3 WHEN 0 THEN 'DE' WHEN 1 THEN 'CN' ELSE 'US' END
FROM numbered;

CREATE TABLE site_dim (
    site TEXT PRIMARY KEY,
    region TEXT NOT NULL,
    manager TEXT NOT NULL
) STRICT;

WITH numbered AS (
    SELECT site, row_number() OVER (ORDER BY site) AS rn
    FROM (SELECT DISTINCT site FROM machine)
)
INSERT INTO site_dim
SELECT site, 'region-' || (rn % 5), 'mgr-' || rn
FROM numbered;

DROP TABLE IF EXISTS report_jobpart;
CREATE TABLE report_jobpart AS
SELECT j.job_id, m.machine_id, m.site, sd.region, j.technician,
       jp.part_no, p.part_price, v.vendor, j.done_on
FROM job AS j
JOIN machine AS m ON m.machine_id = j.machine_id
JOIN site_dim AS sd ON sd.site = m.site
JOIN job_part AS jp ON jp.job_id = j.job_id
JOIN part AS p ON p.part_no = jp.part_no
JOIN vendor AS v ON v.part_no = p.part_no;

CREATE INDEX ix_report_machine ON report_jobpart(machine_id);

WITH normalized AS (
    SELECT m.machine_id, m.site, sd.region, j.technician, v.vendor,
           SUM(p.part_price) AS cost
    FROM job AS j
    JOIN machine AS m ON m.machine_id = j.machine_id
    JOIN site_dim AS sd ON sd.site = m.site
    JOIN job_part AS jp ON jp.job_id = j.job_id
    JOIN part AS p ON p.part_no = jp.part_no
    JOIN vendor AS v ON v.part_no = p.part_no
    WHERE j.done_on >= date('2026-03-01')
    GROUP BY m.machine_id, m.site, sd.region, j.technician, v.vendor
),
denormalized AS (
    SELECT machine_id, site, region, technician, vendor,
           SUM(part_price) AS cost
    FROM report_jobpart
    WHERE done_on >= date('2026-03-01')
    GROUP BY machine_id, site, region, technician, vendor
),
normalized_only AS (
    SELECT * FROM normalized
    EXCEPT
    SELECT * FROM denormalized
),
denormalized_only AS (
    SELECT * FROM denormalized
    EXCEPT
    SELECT * FROM normalized
)
SELECT 'normalized result groups' AS check_name, COUNT(*) AS result_rows,
       SUM(cost) AS total_cost
FROM normalized
UNION ALL
SELECT 'denormalized result groups', COUNT(*), SUM(cost)
FROM denormalized
UNION ALL
SELECT 'normalized-only groups', COUNT(*), NULL
FROM normalized_only
UNION ALL
SELECT 'denormalized-only groups', COUNT(*), NULL
FROM denormalized_only;
