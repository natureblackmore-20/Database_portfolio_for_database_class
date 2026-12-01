.headers on
.mode column

CREATE INDEX IF NOT EXISTS ix_orders_customer_status
    ON orders(customer_id, status);

SELECT 'Grouped reference query' AS query_name;
SELECT c.customer_id, c.name, COUNT(*) AS late_orders
FROM orders AS o
JOIN customer AS c ON c.customer_id = o.customer_id
WHERE o.status = 'late'
GROUP BY c.customer_id, c.name
ORDER BY late_orders DESC, c.customer_id;

SELECT 'Correlated subquery rewrite' AS query_name;
SELECT c.customer_id, c.name,
       (
           SELECT COUNT(*)
           FROM orders AS o
           WHERE o.customer_id = c.customer_id
             AND o.status = 'late'
       ) AS late_orders
FROM customer AS c
WHERE EXISTS (
    SELECT 1
    FROM orders AS o
    WHERE o.customer_id = c.customer_id
      AND o.status = 'late'
)
ORDER BY late_orders DESC, c.customer_id;

SELECT 'Window function rewrite' AS query_name;
SELECT DISTINCT c.customer_id, c.name,
       COUNT(*) OVER (PARTITION BY c.customer_id) AS late_orders
FROM orders AS o
JOIN customer AS c ON c.customer_id = o.customer_id
WHERE o.status = 'late'
ORDER BY late_orders DESC, c.customer_id;

SELECT 'Plans with ix_orders_customer_status' AS section;
EXPLAIN QUERY PLAN
SELECT c.customer_id, c.name, COUNT(*) AS late_orders
FROM orders AS o
JOIN customer AS c ON c.customer_id = o.customer_id
WHERE o.status = 'late'
GROUP BY c.customer_id, c.name
ORDER BY late_orders DESC, c.customer_id;

EXPLAIN QUERY PLAN
SELECT c.customer_id, c.name,
       (
           SELECT COUNT(*)
           FROM orders AS o
           WHERE o.customer_id = c.customer_id
             AND o.status = 'late'
       ) AS late_orders
FROM customer AS c
WHERE EXISTS (
    SELECT 1
    FROM orders AS o
    WHERE o.customer_id = c.customer_id
      AND o.status = 'late'
)
ORDER BY late_orders DESC, c.customer_id;

EXPLAIN QUERY PLAN
SELECT DISTINCT c.customer_id, c.name,
       COUNT(*) OVER (PARTITION BY c.customer_id) AS late_orders
FROM orders AS o
JOIN customer AS c ON c.customer_id = o.customer_id
WHERE o.status = 'late'
ORDER BY late_orders DESC, c.customer_id;
