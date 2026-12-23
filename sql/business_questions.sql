-- Q01: Delivered orders after cleaning, all 16 weeks
SELECT count(*) AS delivered_orders FROM delivered_orders;

-- Q02: Ranked net GMV by city since launch
SELECT city, sum(net_gmv) AS net_gmv_inr,
       rank() OVER (ORDER BY sum(net_gmv) DESC) AS city_rank
FROM delivered_orders WHERE since_launch GROUP BY city ORDER BY city_rank;

-- Q03: Night order share since launch
SELECT count(*) FILTER (WHERE hour_band='night') AS night_orders,
       count(*) AS total_orders,
       round(100.0*count(*) FILTER (WHERE hour_band='night')/nullif(count(*),0),4) AS night_share_pct
FROM delivered_orders WHERE since_launch;

-- Q04: Gross average order value by band
SELECT hour_band, round(avg(gmv),2) AS aov_inr
FROM delivered_orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;

-- Q05: On-time percentage, inclusive of promise
SELECT hour_band, round(100.0*count(*) FILTER (WHERE on_time)/nullif(count(*),0),4) AS on_time_pct
FROM delivered_orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;

-- Q06: Contribution margin per order, including empty store nights
SELECT hour_band, sum(orders)::BIGINT AS orders,
       round(sum(contribution_margin),2) AS total_margin_inr,
       round(sum(contribution_margin)/nullif(sum(orders),0),4) AS margin_per_order_inr
FROM margin_ledger GROUP BY hour_band ORDER BY hour_band;

-- Q07: City with lowest night margin
SELECT city, round(margin_per_order,4) AS night_margin_per_order_inr
FROM margin_by_city_band WHERE hour_band='night' ORDER BY margin_per_order ASC LIMIT 1;

-- Q08: Night repeat rate
WITH per_customer AS (
    SELECT customer_id, count(*) AS orders FROM delivered_orders
    WHERE since_launch AND hour_band='night' GROUP BY customer_id
)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE orders>=2) AS repeat_customers,
    round(100.0*count(*) FILTER (WHERE orders>=2)/nullif(count(*),0),4) AS night_repeat_pct
FROM per_customer;

-- Q09: Refunded GMV share
SELECT hour_band, round(100.0*sum(refund_gmv)/nullif(sum(gmv),0),4) AS refund_rate_pct
FROM delivered_orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;

-- Q10: Duplicate order/event rows removed
SELECT (SELECT count(*) FROM raw_orders)-(SELECT count(*) FROM unique_orders) AS duplicates_removed;

-- Q11: Raw rows stamped UTC (before deduplication)
SELECT count(*) AS raw_utc_rows FROM raw_orders WHERE right(created_at,1)='Z';

-- Q12: Night orders per assigned user, including zero-order users
WITH orders_by_user AS (
    SELECT customer_id, count(*) AS orders
    FROM delivered_orders WHERE since_launch AND hour_band='night' GROUP BY customer_id
), groups AS (
    SELECT a.experiment_group, count(*) AS assigned_users,
        sum(coalesce(o.orders,0)) AS night_orders,
        avg(coalesce(o.orders,0)) AS night_orders_per_user
    FROM experiment_assignment a LEFT JOIN orders_by_user o USING(customer_id)
    GROUP BY a.experiment_group
)
SELECT experiment_group, assigned_users, night_orders,
    round(night_orders_per_user,6) AS night_orders_per_user,
    CASE WHEN experiment_group='free_delivery' THEN
        round(100.0*(night_orders_per_user/(SELECT night_orders_per_user FROM groups WHERE experiment_group='control')-1),4)
    END AS lift_vs_control_pct
FROM groups ORDER BY experiment_group;
