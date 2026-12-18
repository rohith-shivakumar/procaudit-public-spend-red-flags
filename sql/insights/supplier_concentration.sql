-- How concentrated each department's spend is per year: number of suppliers, the share
-- of the largest supplier and the share of the top 10.
WITH supplier_year AS (
    SELECT department, year, supplier_id, supplier, SUM(amount) AS spend
    FROM orders
    WHERE year IS NOT NULL
    GROUP BY department, year, supplier_id, supplier
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY department, year ORDER BY spend DESC) AS rnk,
           SUM(spend)   OVER (PARTITION BY department, year)                    AS dept_total
    FROM supplier_year
)
SELECT department, year,
       COUNT(*)                                                         AS suppliers,
       ROUND(MAX(dept_total), 2)                                        AS spend,
       MAX(CASE WHEN rnk = 1 THEN supplier END)                         AS top_supplier,
       ROUND(100.0 * MAX(CASE WHEN rnk = 1 THEN spend END) / MAX(dept_total), 1) AS top1_pct,
       ROUND(100.0 * SUM(CASE WHEN rnk <= 10 THEN spend END) / MAX(dept_total), 1) AS top10_pct
FROM ranked
GROUP BY department, year
ORDER BY department, year;
