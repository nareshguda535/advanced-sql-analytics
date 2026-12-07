-- RFM segmentation: recency (days since last order, relative to the latest
-- order in the warehouse), frequency (order count) and monetary (spend),
-- bucketed into customer segments.
WITH rfm AS (
    SELECT
        customer_id,
        (SELECT MAX(date_key) FROM fact_orders) - MAX(date_key) AS recency_days,
        COUNT(*) AS frequency,
        SUM(amount) AS monetary
    FROM fact_orders
    GROUP BY customer_id
)
SELECT
    CASE
        WHEN recency_days <= 30 AND frequency >= 5 THEN 'Champions'
        WHEN recency_days <= 60 THEN 'Loyal'
        WHEN recency_days <= 120 THEN 'At Risk'
        ELSE 'Hibernating'
    END AS segment,
    COUNT(*) AS customers,
    ROUND(AVG(monetary), 2) AS avg_monetary
FROM rfm
GROUP BY segment
ORDER BY customers DESC;
