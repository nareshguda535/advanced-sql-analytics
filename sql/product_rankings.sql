-- Product rankings with window functions: per month, each product's revenue,
-- its RANK() within the month and its share of the month's revenue.
SELECT
    year_month,
    category,
    product_name,
    revenue,
    RANK() OVER (PARTITION BY year_month ORDER BY revenue DESC) AS rank_in_month,
    ROUND(revenue / SUM(revenue) OVER (PARTITION BY year_month), 4) AS share_of_month
FROM (
    SELECT
        o.year_month AS year_month,
        p.category AS category,
        p.product_name AS product_name,
        SUM(o.amount) AS revenue
    FROM fact_orders o
    JOIN dim_product p ON p.product_id = o.product_id
    GROUP BY o.year_month, p.category, p.product_name
) AS monthly
ORDER BY year_month, rank_in_month;
