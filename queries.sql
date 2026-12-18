-- queries.sql — six reporting queries, plus an integrity check.
-- To run: psql -U username -d shop -f queries.sql
-- (After running schema.sql and seed.sql.)
-- Each query has a comment saying what it demonstrates, and the result
-- expected from the sample data in seed.sql.

-- ============================================================
-- 1. Orders with the customer's name (JOIN)
-- Demonstrates: joining two tables, and ordering.
-- Expected: 8 rows; the first is order 8, Emily Carter, 47.50.
-- ============================================================
SELECT
    o.id       AS order_id,
    c.name     AS customer,
    o.order_date,
    o.total,
    o.status
FROM orders o
JOIN customers c ON c.id = o.customer_id
ORDER BY o.order_date DESC;

-- ============================================================
-- 2. Total spent by customer (JOIN + GROUP BY + SUM)
-- Demonstrates: aggregation, and LEFT JOIN (customers with no orders
-- still appear, with 0 — that is why it is a LEFT JOIN, not a JOIN).
-- Expected: Emily Carter 104.50 (3 orders) first; Ryan, Sophie and
-- Jack with 0 orders and 0.00 at the end of the list.
-- ============================================================
SELECT
    c.name                         AS customer,
    COUNT(o.id)                    AS order_count,
    COALESCE(SUM(o.total), 0)      AS total_spent
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name
ORDER BY total_spent DESC;

-- ============================================================
-- 3. Best-selling products (JOIN + GROUP BY + SUM + LIMIT)
-- Demonstrates: joining through the joining table, aggregating by
-- product, and keeping only the top rows.
-- Expected: filter coffee first, with 6 units sold.
-- ============================================================
SELECT
    p.name                              AS product,
    SUM(oi.quantity)                    AS units_sold,
    SUM(oi.quantity * oi.unit_price)    AS revenue
FROM order_items oi
JOIN products p ON p.id = oi.product_id
GROUP BY p.id, p.name
ORDER BY units_sold DESC
LIMIT 5;

-- ============================================================
-- 4. Average order value (AVG)
-- Demonstrates: a simple aggregate function, with rounding.
-- Expected: 28.50 (the 8 orders add up to 228.00, divided by 8).
-- ============================================================
SELECT ROUND(AVG(total), 2) AS average_order_value
FROM orders;

-- ============================================================
-- 5. Orders by month (DATE_TRUNC + GROUP BY)
-- Demonstrates: grouping by a period of time — the basis of any
-- monthly report or dashboard.
-- Expected: 2026-11 -> 4 orders, 102.50; 2026-12 -> 4 orders, 125.50.
-- ============================================================
SELECT
    DATE_TRUNC('month', order_date) AS month,
    COUNT(*)                        AS order_count,
    SUM(total)                      AS month_total
FROM orders
GROUP BY month
ORDER BY month;

-- ============================================================
-- 6. Products that have never sold (LEFT JOIN + IS NULL)
-- Demonstrates: the "anti-join" pattern — finding what has no match
-- in another table. A classic interview question.
-- Expected: no products — all 10 have sold at least once. (To see it
-- return a row, delete the items for product 10 and run it again.)
-- ============================================================
SELECT p.id, p.name, p.price, p.stock
FROM products p
LEFT JOIN order_items oi ON oi.product_id = p.id
WHERE oi.id IS NULL;

-- ============================================================
-- Bonus — integrity check: does the total stored on each order match
-- the sum of its items? (GROUP BY + HAVING)
-- Demonstrates: comparing aggregates with HAVING.
-- Expected: 0 rows — every total is right, because the API calculates
-- the total on the server (see crud.py, create_order).
-- ============================================================
SELECT
    o.id                                AS order_id,
    o.total                             AS stored_total,
    SUM(oi.quantity * oi.unit_price)    AS calculated_total
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
GROUP BY o.id, o.total
HAVING o.total <> SUM(oi.quantity * oi.unit_price);
