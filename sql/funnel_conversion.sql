-- Funnel conversion: distinct users per step and each step as a percentage
-- of the top of the funnel (visits).
WITH counts AS (
    SELECT step, COUNT(DISTINCT user_id) AS users
    FROM fact_events
    GROUP BY step
),
top AS (
    SELECT users AS top_users FROM counts WHERE step = 'visit'
)
SELECT
    c.step,
    c.users,
    ROUND(100.0 * c.users / top.top_users, 2) AS pct_of_visits
FROM counts c
CROSS JOIN top
ORDER BY CASE c.step
    WHEN 'visit' THEN 1
    WHEN 'signup' THEN 2
    WHEN 'cart' THEN 3
    WHEN 'purchase' THEN 4
END;
