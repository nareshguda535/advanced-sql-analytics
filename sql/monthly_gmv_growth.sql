-- Monthly GMV with LAG() window function: gross merchandise value per month,
-- previous month's GMV and month-over-month growth percentage.
SELECT
    year_month,
    SUM(amount) AS gmv,
    LAG(SUM(amount)) OVER (ORDER BY year_month) AS prev_gmv,
    ROUND(
        100.0 * (SUM(amount) - LAG(SUM(amount)) OVER (ORDER BY year_month))
        / LAG(SUM(amount)) OVER (ORDER BY year_month),
        2
    ) AS growth_pct
FROM fact_orders
GROUP BY year_month
ORDER BY year_month;
