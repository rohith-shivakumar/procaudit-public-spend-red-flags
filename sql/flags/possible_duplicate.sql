-- Possible duplicate: another order from the same department to the same supplier for
-- exactly the same amount in the same quarter (or within :dup_gap quarters).
-- When the quarter is unknown, the same year is used instead.
-- Both orders of a pair are flagged. Regular fixed payments (rent, licences) will show
-- up here too; a flag means "check it", not "it is wrong".
SELECT DISTINCT a.po_id
FROM orders AS a
JOIN orders AS b
  ON  a.department  = b.department
  AND a.supplier_id = b.supplier_id
  AND a.po_id      <> b.po_id
  AND ABS(a.amount - b.amount) < 0.005
  AND (
        (a.quarter_index IS NOT NULL AND b.quarter_index IS NOT NULL
         AND ABS(a.quarter_index - b.quarter_index) <= :dup_gap)
     OR ((a.quarter_index IS NULL OR b.quarter_index IS NULL) AND a.year = b.year)
      );
