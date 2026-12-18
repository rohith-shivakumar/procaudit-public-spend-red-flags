-- Dominant supplier: the supplier received at least :dominant_share of the department's
-- published spend in that year. Only department-years with at least
-- :dominant_min_orders orders count, so a department with three orders is not flagged.
WITH dept_year AS (
    SELECT department, year, SUM(amount) AS dept_total, COUNT(*) AS dept_orders
    FROM orders
    WHERE year IS NOT NULL
    GROUP BY department, year
),
supplier_year AS (
    SELECT department, year, supplier_id, SUM(amount) AS supplier_total
    FROM orders
    WHERE year IS NOT NULL
    GROUP BY department, year, supplier_id
)
SELECT o.po_id
FROM orders AS o
JOIN supplier_year AS s
  ON s.department = o.department AND s.year = o.year AND s.supplier_id = o.supplier_id
JOIN dept_year AS d
  ON d.department = o.department AND d.year = o.year
WHERE d.dept_orders >= :dominant_min_orders
  AND s.supplier_total * 1.0 / d.dept_total >= :dominant_share;
