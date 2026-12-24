"""Generate public, aggregate-only dashboard assets from validated local data."""
import json
import duckdb
from src.cleaning import ROOT, load, validate, audit
from src.economics import build_economics, check_economics
from src.experiment import build_experiment, analyze

ASSETS=ROOT/"dashboard/assets"

# Each aggregate is computed for the exact selection, rather than combining
# distinct-customer counts across weeks or cities.
EXPAND = """
CROSS JOIN LATERAL (VALUES ('all'), ('city:' || city), ('store:' || store_id)) s(scope)
CROSS JOIN LATERAL (VALUES ('all'), (hour_band)) b(band)
CROSS JOIN LATERAL (VALUES ('all'), (week_start::VARCHAR)) w(week)
CROSS JOIN LATERAL (VALUES ('all'), (experiment_group)) g(arm)
"""


def export(conn, destination=ASSETS):
    destination.mkdir(parents=True, exist_ok=True)
    conn.execute(f"""CREATE OR REPLACE TABLE dashboard_customer_counts AS
        SELECT scope,band,week,arm,customer_id,count(*) orders,
               count(*) FILTER (WHERE on_time) on_time_orders
        FROM delivered_orders {EXPAND}
        WHERE since_launch
        GROUP BY ALL""")
    conn.execute("""CREATE OR REPLACE TABLE dashboard_customers AS
        SELECT scope,band,week,arm,count(*) unique_customers,
          count(*) FILTER (WHERE orders>=2) repeat_customers,
          sum(orders)::BIGINT orders, sum(on_time_orders)::BIGINT on_time_orders
        FROM dashboard_customer_counts GROUP BY ALL""")

    # Cost entries for empty nights belong to all-arm results only; no group
    # incurred a directly attributable customer/order cost in those entries.
    conn.execute(f"""CREATE OR REPLACE TABLE dashboard_money AS
        SELECT scope,band,week,arm,sum(orders)::BIGINT orders,
          sum(gmv) gmv, sum(net_gmv) net_gmv, sum(refund_gmv) refund_gmv,
          sum(net_revenue) net_revenue, sum(rider_cost) rider_cost,
          sum(packaging_cost) packaging_cost, sum(store_cost) store_cost,
          sum(contribution_margin) total_margin
        FROM margin_ledger {EXPAND}
        WHERE arm IS NOT NULL GROUP BY ALL""")
    conn.execute("""CREATE OR REPLACE TABLE dashboard_metrics AS
        SELECT m.*,coalesce(c.unique_customers,0) unique_customers,
          coalesce(c.repeat_customers,0) repeat_customers,
          coalesce(c.on_time_orders,0) on_time_orders
        FROM dashboard_money m LEFT JOIN dashboard_customers c USING(scope,band,week,arm)""")
    conn.execute(f"""CREATE OR REPLACE TABLE dashboard_hourly AS
        SELECT scope,band,week,arm,hour_ist,sum(orders)::BIGINT orders,
          sum(gmv) gmv,sum(contribution_margin) total_margin
        FROM margin_ledger {EXPAND}
        WHERE arm IS NOT NULL AND hour_ist IS NOT NULL GROUP BY ALL""")
    # Export no identifiers other than the store/city dimension; no customer rows.
    for table in ["dashboard_metrics","dashboard_hourly"]:
        conn.execute(f"COPY (SELECT * FROM {table} ORDER BY scope,band,week,arm) TO ? (HEADER, DELIMITER ',')",
                     [str(destination/f"{table}.csv")])
    conn.execute("COPY (SELECT store_id,city,night_enabled FROM stores ORDER BY city,store_id) TO ? (HEADER, DELIMITER ',')",[str(destination/"stores.csv")])
    r=analyze(conn)
    (destination/"experiment.json").write_text(json.dumps(r,indent=2,default=str)+"\n")
    (destination/"data_quality.json").write_text(json.dumps(audit(conn),indent=2,default=str)+"\n")


def main():
    with duckdb.connect() as conn:
        load(conn);validate(conn);build_economics(conn);check_economics(conn);build_experiment(conn)
        export(conn)
        print("Aggregate dashboard metrics:",conn.execute("SELECT count(*) FROM dashboard_metrics").fetchone()[0])
        print("Aggregate hourly rows:",conn.execute("SELECT count(*) FROM dashboard_hourly").fetchone()[0])


if __name__=="__main__":
    main()
