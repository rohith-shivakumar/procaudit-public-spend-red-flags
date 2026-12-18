-- Quarterly spend per department-year and the Q4 / average(Q1-Q3) ratio.
WITH quarter_spend AS (
    SELECT department, year, quarter, SUM(amount) AS spend
    FROM orders
    WHERE year IS NOT NULL AND quarter IS NOT NULL
    GROUP BY department, year, quarter
)
SELECT department, year,
       ROUND(SUM(CASE WHEN quarter = 1 THEN spend END), 2) AS q1,
       ROUND(SUM(CASE WHEN quarter = 2 THEN spend END), 2) AS q2,
       ROUND(SUM(CASE WHEN quarter = 3 THEN spend END), 2) AS q3,
       ROUND(SUM(CASE WHEN quarter = 4 THEN spend END), 2) AS q4,
       ROUND(SUM(CASE WHEN quarter = 4 THEN spend END)
             / (SUM(CASE WHEN quarter < 4 THEN spend END) / 3.0), 2) AS q4_ratio,
       COUNT(CASE WHEN quarter < 4 THEN 1 END)             AS quarters_before_q4
FROM quarter_spend
GROUP BY department, year
ORDER BY department, year;
