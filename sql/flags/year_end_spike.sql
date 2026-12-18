-- Year-end spike: a Q4 order in a department-year where Q4 spend was at least
-- :year_end_ratio times the average of Q1-Q3 ("use it or lose it" budget spending).
-- Only years with orders in all of Q1-Q3 are tested.
WITH quarter_spend AS (
    SELECT department, year, quarter, SUM(amount) AS spend
    FROM orders
    WHERE year IS NOT NULL AND quarter IS NOT NULL
    GROUP BY department, year, quarter
),
dept_year AS (
    SELECT department, year,
           SUM(CASE WHEN quarter = 4 THEN spend END)        AS q4_spend,
           SUM(CASE WHEN quarter < 4 THEN spend END) / 3.0  AS q1_q3_avg,
           COUNT(CASE WHEN quarter < 4 THEN 1 END)          AS quarters_before_q4
    FROM quarter_spend
    GROUP BY department, year
)
SELECT o.po_id
FROM orders AS o
JOIN dept_year AS d
  ON d.department = o.department AND d.year = o.year
WHERE o.quarter = 4
  AND d.quarters_before_q4 = 3
  AND d.q4_spend >= :year_end_ratio * d.q1_q3_avg;
