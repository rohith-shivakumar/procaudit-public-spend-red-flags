-- Large order: the order value is in the top 5 % (:large_pct_rank) of that department's
-- orders. Departments with fewer than 20 orders are skipped.
WITH ranked AS (
    SELECT po_id,
           PERCENT_RANK() OVER (PARTITION BY department ORDER BY amount) AS pct_rank,
           COUNT(*)       OVER (PARTITION BY department)                 AS dept_orders
    FROM orders
)
SELECT po_id
FROM ranked
WHERE dept_orders >= 20
  AND pct_rank >= :large_pct_rank;
