-- Intent-to-treat: one row per assigned customer, including zero-order customers.
CREATE OR REPLACE TABLE experiment_users AS
WITH per_user AS (
    SELECT customer_id,
        count(*) FILTER (WHERE NOT since_launch) AS pre_orders,
        sum(gmv) FILTER (WHERE NOT since_launch) AS pre_gmv,
        count(*) FILTER (WHERE since_launch AND hour_band='day') AS day_orders,
        count(*) FILTER (WHERE since_launch AND hour_band='night') AS night_orders,
        sum(gmv) FILTER (WHERE since_launch AND hour_band='night') AS night_gmv,
        sum(margin_before_store_cost) FILTER (WHERE since_launch AND hour_band='night') AS night_variable_margin,
        sum(contribution_margin) FILTER (WHERE since_launch AND hour_band='night') AS night_allocated_margin,
        sum(margin_before_store_cost) FILTER (WHERE since_launch) AS all_variable_margin
    FROM order_economics GROUP BY customer_id
)
SELECT a.customer_id, a.experiment_group, c.city, c.signup_date,
    date_diff('day',c.signup_date,DATE '2026-09-28') AS tenure_days,
    coalesce(p.pre_orders,0) AS pre_orders, coalesce(p.pre_gmv,0) AS pre_gmv,
    coalesce(p.day_orders,0) AS day_orders, coalesce(p.night_orders,0) AS night_orders,
    (coalesce(p.night_orders,0)>0)::INTEGER AS night_conversion,
    coalesce(p.night_gmv,0) AS night_gmv,
    coalesce(p.night_variable_margin,0) AS night_variable_margin,
    coalesce(p.night_allocated_margin,0) AS night_allocated_margin,
    coalesce(p.all_variable_margin,0) AS all_variable_margin
FROM experiment_assignment a JOIN customers c USING(customer_id) LEFT JOIN per_user p USING(customer_id);

CREATE OR REPLACE TABLE experiment_user_weeks AS
WITH weeks AS (
    SELECT d::DATE AS week_start FROM generate_series(DATE '2026-09-28',DATE '2026-11-16',INTERVAL '7 days') t(d)
), weekly AS (
    SELECT customer_id,week_start,count(*) AS night_orders
    FROM delivered_orders WHERE since_launch AND hour_band='night' GROUP BY ALL
)
SELECT u.customer_id, u.experiment_group, w.week_start,coalesce(o.night_orders,0) AS night_orders
FROM experiment_users u CROSS JOIN weeks w
LEFT JOIN weekly o ON o.customer_id=u.customer_id AND o.week_start=w.week_start;
