.headers on
.mode column

DROP INDEX IF EXISTS ix_job_tech;

SELECT 'Baseline: technician equality' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM maint_job WHERE technician = 'Beier';

SELECT 'Baseline: machine name equality' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM machine WHERE machine_name = 'cnc-02';

SELECT 'Baseline: leading-wildcard LIKE' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM maint_job WHERE technician LIKE '%ei%';

CREATE INDEX ix_job_tech ON maint_job(technician);

SELECT 'With ix_job_tech: technician equality' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM maint_job WHERE technician = 'Beier';

SELECT 'With ix_job_tech: machine name equality' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM machine WHERE machine_name = 'cnc-02';

SELECT 'With ix_job_tech: leading-wildcard LIKE' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM maint_job WHERE technician LIKE '%ei%';

SELECT 'With ix_job_tech: function-wrapped technician' AS case_name;
EXPLAIN QUERY PLAN
SELECT * FROM maint_job WHERE lower(technician) = 'beier';

DROP INDEX ix_job_tech;
