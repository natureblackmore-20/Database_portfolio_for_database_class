PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS work_order_part;
DROP TABLE IF EXISTS work_order;
DROP TABLE IF EXISTS example_part;

CREATE TABLE work_order (
    order_id INTEGER PRIMARY KEY
);

CREATE TABLE example_part (
    part_no TEXT PRIMARY KEY
);

CREATE TABLE work_order_part (
    order_id INTEGER NOT NULL REFERENCES work_order(order_id),
    part_no TEXT NOT NULL REFERENCES example_part(part_no),
    PRIMARY KEY (order_id, part_no)
);

INSERT INTO work_order VALUES (1), (2);
INSERT INTO example_part VALUES ('P-1001'), ('P-1002'), ('P-1003');
INSERT INTO work_order_part VALUES
    (1, 'P-1001'),
    (1, 'P-1002'),
    (2, 'P-1001');

SELECT order_id, COUNT(*) AS parts_on_order
FROM work_order_part
GROUP BY order_id
ORDER BY order_id;

SELECT part_no, COUNT(*) AS orders_using_part
FROM work_order_part
GROUP BY part_no
ORDER BY part_no;
