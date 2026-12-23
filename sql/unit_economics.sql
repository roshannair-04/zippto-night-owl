-- The challenge window is 16 weeks: 2026-08-03 through 2026-11-22 IST.
-- Cost sheet defines primary revenue as 0.22 * (GMV - discount) + delivery fee.
CREATE OR REPLACE TABLE store_nights AS
WITH calendar AS (
    SELECT d::DATE AS order_date
    FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL '1 day') t(d)
),
night_demand AS (
    SELECT store_id, order_date, count(*) AS orders
    FROM delivered_orders WHERE since_launch AND hour_band='night'
    GROUP BY ALL
)
SELECT s.store_id, s.city, c.order_date,
    coalesce(d.orders, 0) AS night_orders, p.night_store_cost AS night_store_cost
FROM stores s CROSS JOIN calendar c CROSS JOIN cost_parameters p
LEFT JOIN night_demand d ON d.store_id=s.store_id AND d.order_date=c.order_date
WHERE s.night_enabled;

CREATE OR REPLACE TABLE order_economics AS
WITH costs AS (
    SELECT o.*, p.goods_margin * (o.gmv-o.discount)+o.delivery_fee AS net_revenue,
        p.goods_margin * o.refund_gmv AS refund_margin_adjustment,
        h.rider_cost_per_order AS rider_cost, p.packaging_cost AS packaging_cost,
        CASE WHEN o.since_launch AND o.hour_band='night'
             THEN n.night_store_cost::DOUBLE / nullif(n.night_orders,0) ELSE 0.0 END AS allocated_store_cost
    FROM delivered_orders o CROSS JOIN cost_parameters p
    LEFT JOIN rider_hour_cost h ON h.hour=o.hour_ist
    LEFT JOIN store_nights n ON n.store_id=o.store_id AND n.order_date=o.order_date
)
SELECT *, net_revenue-rider_cost-packaging_cost AS margin_before_store_cost,
    net_revenue-rider_cost-packaging_cost-allocated_store_cost AS contribution_margin,
    net_revenue-rider_cost-packaging_cost-allocated_store_cost-refund_margin_adjustment AS refund_adjusted_margin
FROM costs;

-- Ledger rows for zero-order nights preserve the fixed charge at every aggregation level.
CREATE OR REPLACE TABLE margin_ledger AS
SELECT city, store_id, order_date, week_start, hour_band, hour_ist, experiment_group,
    1 AS orders, gmv, refund_gmv, net_gmv, discount, delivery_fee,
    net_revenue, rider_cost, packaging_cost, allocated_store_cost AS store_cost,
    contribution_margin, refund_adjusted_margin
FROM order_economics WHERE since_launch
UNION ALL
SELECT city, store_id, order_date, date_trunc('week',order_date)::DATE, 'night',
    NULL, NULL, 0, 0,0,0,0,0,0,0,0,night_store_cost,
    -night_store_cost,-night_store_cost
FROM store_nights WHERE night_orders=0;

CREATE OR REPLACE VIEW margin_by_city_band AS
SELECT city, hour_band, sum(orders)::BIGINT AS orders,
    sum(gmv) AS gmv, sum(discount) AS discount, sum(delivery_fee) AS delivery_fee,
    sum(net_revenue) AS net_revenue, sum(rider_cost) AS rider_cost,
    sum(packaging_cost) AS packaging_cost, sum(store_cost) AS store_cost,
    sum(contribution_margin) AS contribution_margin,
    sum(contribution_margin)/nullif(sum(orders),0) AS margin_per_order,
    sum(refund_adjusted_margin)/nullif(sum(orders),0) AS refund_adjusted_margin_per_order
FROM margin_ledger GROUP BY ALL;
