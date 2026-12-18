-- The 20 suppliers with the highest published spend across all departments.
SELECT supplier_id, supplier,
       COUNT(*)                                                    AS orders,
       COUNT(DISTINCT department)                                  AS departments,
       ROUND(SUM(amount), 2)                                       AS spend,
       ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM orders), 2) AS pct_of_all_spend
FROM orders
GROUP BY supplier_id, supplier
ORDER BY spend DESC
LIMIT 20;
