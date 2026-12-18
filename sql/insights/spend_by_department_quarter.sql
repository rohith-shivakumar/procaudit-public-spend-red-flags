-- Spend and order count per department and quarter.
SELECT department, year, quarter,
       COUNT(*)              AS orders,
       ROUND(SUM(amount), 2) AS spend
FROM orders
WHERE year IS NOT NULL AND quarter IS NOT NULL
GROUP BY department, year, quarter
ORDER BY department, year, quarter;
