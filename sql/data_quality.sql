-- Inputs: raw_orders (all columns text), customers, stores, riders, experiment_assignment.
-- Never infer timestamp timezone from the host. Convert UTC explicitly to IST.
CREATE OR REPLACE TABLE normalized_orders AS
SELECT order_id, customer_id, store_id, rider_id,
    CASE lower(trim(city))
        WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
        WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
        WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
    END AS city,
    CASE
        WHEN source_system = 'legacy_pos' AND right(created_at, 1) = 'Z'
            THEN CAST(replace(replace(created_at, 'T', ' '), 'Z', '') AS TIMESTAMP) + INTERVAL '330 minutes'
        WHEN source_system = 'app' AND right(created_at, 1) <> 'Z'
            THEN CAST(created_at AS TIMESTAMP)
    END AS created_at_ist,
    status,
    CAST(gmv AS DECIMAL(18,2)) AS gmv,
    CAST(discount AS DECIMAL(18,2)) AS discount,
    CAST(delivery_fee AS DECIMAL(18,2)) AS delivery_fee,
    promo_code,
    CAST(promised_minutes AS INTEGER) AS promised_minutes,
    CAST(delivered_minutes AS DOUBLE) AS delivered_minutes,
    CAST(is_test AS BOOLEAN) AS is_test
FROM raw_orders;

-- Source system is deliberately omitted: it is an encoding attribute, not order identity.
CREATE OR REPLACE TABLE unique_orders AS SELECT DISTINCT * FROM normalized_orders;

CREATE OR REPLACE TABLE refunds AS
SELECT order_id AS refund_id, regexp_replace(order_id, '-R$', '') AS original_order_id,
    customer_id, store_id, city, created_at_ist AS refund_at_ist, -gmv AS refund_gmv
FROM unique_orders
WHERE status = 'REFUNDED' AND NOT is_test;

CREATE OR REPLACE TABLE delivered_orders AS
WITH refund_totals AS (
    SELECT original_order_id, sum(refund_gmv) AS refund_gmv, count(*) AS refund_rows
    FROM refunds GROUP BY original_order_id
)
SELECT o.*, CAST(o.created_at_ist AS DATE) AS order_date,
    hour(o.created_at_ist) AS hour_ist,
    CASE WHEN hour(o.created_at_ist) < 4 THEN 'night' ELSE 'day' END AS hour_band,
    date_trunc('week', o.created_at_ist)::DATE AS week_start,
    o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
    o.delivered_minutes <= o.promised_minutes AS on_time,
    coalesce(r.refund_gmv, 0)::DECIMAL(18,2) AS refund_gmv,
    (o.gmv - coalesce(r.refund_gmv, 0))::DECIMAL(18,2) AS net_gmv,
    coalesce(r.refund_rows, 0) AS refund_rows,
    e.experiment_group, s.night_enabled
FROM unique_orders o
LEFT JOIN refund_totals r ON r.original_order_id = o.order_id
LEFT JOIN experiment_assignment e ON e.customer_id = o.customer_id
LEFT JOIN stores s ON s.store_id = o.store_id
WHERE o.status = 'DELIVERED' AND NOT o.is_test;
