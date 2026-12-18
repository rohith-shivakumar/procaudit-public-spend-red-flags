-- Suppliers used by three or more departments. Not a red flag: these are candidates
-- for a shared, centrally negotiated contract.
SELECT supplier_id, supplier,
       COUNT(DISTINCT department)              AS departments,
       GROUP_CONCAT(DISTINCT department)       AS department_list,
       COUNT(*)                                AS orders,
       ROUND(SUM(amount), 2)                   AS spend
FROM orders
GROUP BY supplier_id, supplier
HAVING COUNT(DISTINCT department) >= 3
ORDER BY spend DESC;
