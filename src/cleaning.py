"""Reproducible cleaning; outputs are local and excluded from Git."""
from pathlib import Path
import json
import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"


def scalar(conn, query):
    return conn.execute(query).fetchone()[0]


def load(conn, raw_dir=RAW):
    for name in ("orders", "customers", "stores", "riders", "experiment_assignment"):
        table = "raw_orders" if name == "orders" else name
        conn.execute(
            f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv_auto(?, all_varchar={'true' if name == 'orders' else 'false'})",
            [str(raw_dir / f"{name}.csv")],
        )
    conn.execute((ROOT / "sql" / "data_quality.sql").read_text())


def validate(conn):
    checks = {
        "unknown city or timestamp": "SELECT count(*) FROM normalized_orders WHERE city IS NULL OR created_at_ist IS NULL",
        "conflicting records per ID": "SELECT count(*) FROM (SELECT order_id FROM unique_orders GROUP BY order_id HAVING count(*)>1)",
        "invalid status": "SELECT count(*) FROM unique_orders WHERE status NOT IN ('CANCELLED','DELIVERED','REFUNDED') OR status IS NULL",
        "orphan or inconsistent refunds": """SELECT count(*) FROM refunds r LEFT JOIN unique_orders o
            ON r.original_order_id=o.order_id AND o.status='DELIVERED' AND NOT o.is_test
            WHERE o.order_id IS NULL OR r.customer_id<>o.customer_id OR r.store_id<>o.store_id OR r.city<>o.city OR r.refund_gmv<=0""",
        "invalid delivered values": """SELECT count(*) FROM delivered_orders WHERE gmv<=0 OR discount<0 OR discount>gmv
            OR delivery_fee<0 OR delivered_minutes IS NULL OR delivered_minutes<0 OR promised_minutes<=0
            OR refund_gmv<0 OR net_gmv<0 OR experiment_group IS NULL OR night_enabled IS NULL""",
        "night on disabled store after launch": "SELECT count(*) FROM delivered_orders WHERE since_launch AND hour_band='night' AND NOT night_enabled",
        "missing or inconsistent dimensions": """SELECT count(*) FROM delivered_orders o
            LEFT JOIN customers c USING(customer_id) LEFT JOIN stores s USING(store_id) LEFT JOIN riders r USING(rider_id)
            WHERE c.customer_id IS NULL OR s.store_id IS NULL OR r.rider_id IS NULL OR o.city<>s.city OR o.city<>r.city""",
        "duplicate delivered ID": "SELECT count(*)-count(DISTINCT order_id) FROM delivered_orders",
        "unreconciled refund GMV": "SELECT abs((SELECT coalesce(sum(refund_gmv),0) FROM refunds)-(SELECT coalesce(sum(refund_gmv),0) FROM delivered_orders))",
        "delivered count mismatch": "SELECT abs((SELECT count(*) FROM unique_orders WHERE status='DELIVERED' AND NOT is_test)-(SELECT count(*) FROM delivered_orders))",
    }
    for table, key in (("customers","customer_id"),("stores","store_id"),("riders","rider_id"),("experiment_assignment","customer_id")):
        checks[f"duplicate or null {table} key"] = f"SELECT count(*)-count(DISTINCT {key}) FROM {table}"
    failures = {name: scalar(conn, sql) for name, sql in checks.items()}
    if any(failures.values()):
        raise ValueError(f"Data validation failed: {failures}")
    return failures


def audit(conn):
    queries = {
        "raw_rows": "SELECT count(*) FROM raw_orders",
        "exact_duplicates": "SELECT count(*)-(SELECT count(*) FROM (SELECT DISTINCT * FROM raw_orders)) FROM raw_orders",
        "all_duplicates": "SELECT (SELECT count(*) FROM raw_orders)-(SELECT count(*) FROM unique_orders)",
        "unique_rows": "SELECT count(*) FROM unique_orders",
        "raw_utc_rows": "SELECT count(*) FROM raw_orders WHERE right(created_at,1)='Z'",
        "raw_city_alias_rows": "SELECT count(*) FROM raw_orders WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')",
        "utc_rows_changing_night_classification": """SELECT count(*) FROM raw_orders WHERE source_system='legacy_pos' AND
            ((hour(CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP))<4) <>
            (hour(CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)+INTERVAL '330 minutes')<4))""",
        "raw_test_rows": "SELECT count(*) FROM raw_orders WHERE is_test::BOOLEAN",
        "unique_test_rows": "SELECT count(*) FROM unique_orders WHERE is_test",
        "unique_cancelled_non_test": "SELECT count(*) FROM unique_orders WHERE status='CANCELLED' AND NOT is_test",
        "raw_refund_rows": "SELECT count(*) FROM raw_orders WHERE status='REFUNDED'",
        "unique_refund_rows": "SELECT count(*) FROM refunds",
        "clean_delivered_rows": "SELECT count(*) FROM delivered_orders",
        "refunds_after_observation_end": "SELECT count(*) FROM refunds WHERE refund_at_ist>=TIMESTAMP '2026-11-23'",
        "raw_missing_promo_code": "SELECT count(*) FROM raw_orders WHERE promo_code IS NULL",
        "raw_missing_delivered_minutes": "SELECT count(*) FROM raw_orders WHERE delivered_minutes IS NULL",
        "clean_missing_delivered_minutes": "SELECT count(*) FROM delivered_orders WHERE delivered_minutes IS NULL",
        "clean_missing_promo_code": "SELECT count(*) FROM delivered_orders WHERE promo_code IS NULL",
        "clean_test_rows": "SELECT count(*) FROM delivered_orders WHERE is_test",
        "clean_non_delivered_rows": "SELECT count(*) FROM delivered_orders WHERE status<>'DELIVERED'",
        "clean_noncanonical_city_rows": "SELECT count(*) FROM delivered_orders WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad') OR city IS NULL",
        "clean_duplicate_rows": "SELECT count(*)-count(DISTINCT order_id) FROM delivered_orders",
    }
    results = {name: scalar(conn, sql) for name, sql in queries.items()}
    results["normalized_additional_duplicates"] = results["all_duplicates"] - results["exact_duplicates"]
    results["validation"] = validate(conn)
    results["raw_city_counts"] = dict(conn.execute("SELECT city,count(*) FROM raw_orders GROUP BY city ORDER BY city").fetchall())
    results["clean_city_counts"] = dict(conn.execute("SELECT city,count(*) FROM delivered_orders GROUP BY city ORDER BY city").fetchall())
    results["status_counts_unique"] = [
        {"status": status, "is_test": test, "rows": count}
        for status, test, count in conn.execute("SELECT status,is_test,count(*) FROM unique_orders GROUP BY ALL ORDER BY ALL").fetchall()
    ]
    return results


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with duckdb.connect() as conn:
        load(conn)
        report = audit(conn)
        for table in ("delivered_orders", "refunds", "customers", "stores", "riders", "experiment_assignment"):
            conn.execute(f"COPY {table} TO ? (FORMAT PARQUET)", [str(OUT / f"{table}.parquet")])
        (OUT / "data_quality.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
        print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
