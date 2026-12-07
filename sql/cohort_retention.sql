-- Cohort retention: for each signup cohort, how many customers were active
-- (placed >= 1 order) in each month after signup. month_number 0 = signup month.
SELECT
    c.signup_month AS cohort_month,
    o.year_month AS order_month,
    (CAST(substr(o.year_month, 1, 4) AS INTEGER) * 12 + CAST(substr(o.year_month, 6, 2) AS INTEGER))
    - (CAST(substr(c.signup_month, 1, 4) AS INTEGER) * 12 + CAST(substr(c.signup_month, 6, 2) AS INTEGER))
        AS month_number,
    COUNT(DISTINCT o.customer_id) AS active_customers
FROM fact_orders o
JOIN dim_customer c ON c.customer_id = o.customer_id
GROUP BY cohort_month, order_month, month_number
ORDER BY cohort_month, month_number;
