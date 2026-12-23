import csv
from datetime import datetime, timedelta
from decimal import Decimal

import duckdb
import pytest

from src.cleaning import RAW, audit, load


def write_csv(path, header, rows):
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def test_timezone_duplicate_refund_and_boundary(tmp_path):
    fields = "order_id customer_id store_id rider_id city created_at source_system status gmv discount delivery_fee promo_code promised_minutes delivered_minutes is_test".split()
    def order(oid, city, ts, system, status="DELIVERED", gmv="100", minutes="10", test="False"):
        return [oid, "C1", "S1", "R1", city, ts, system, status, gmv, "0", "0", "", "10", minutes, test]
    write_csv(tmp_path / "orders.csv", fields, [
        order("O1", "BLR", "2026-09-27T18:30:00Z", "legacy_pos"),
        order("O1", "Bengaluru", "2026-09-28 00:00:00", "app"),
        order("O1-R", "Bangalore", "2026-09-29 10:00:00", "app", "REFUNDED", "-25", ""),
        order("O2", "Bengaluru", "2026-09-28 04:00:00", "app"),
        order("T1", "Bengaluru", "2026-09-28 00:00:00", "app", test="True"),
        order("O3", "Bengaluru", "2026-09-28 12:00:00", "app", "CANCELLED", minutes=""),
    ])
    write_csv(tmp_path / "customers.csv", ["customer_id","city","signup_date"], [["C1","Bengaluru","2026-01-01"]])
    write_csv(tmp_path / "stores.csv", ["store_id","city","night_enabled"], [["S1","Bengaluru",True]])
    write_csv(tmp_path / "riders.csv", ["rider_id","city"], [["R1","Bengaluru"]])
    write_csv(tmp_path / "experiment_assignment.csv", ["customer_id","experiment_group","assigned_at"], [["C1","control","2026-09-28"]])
    with duckdb.connect() as conn:
        load(conn, tmp_path)
        result = audit(conn)
        assert result["all_duplicates"] == 1
        assert result["clean_delivered_rows"] == 2
        assert conn.execute("SELECT order_id,hour_band,since_launch,refund_gmv,net_gmv,on_time FROM delivered_orders ORDER BY order_id").fetchall() == [
            ("O1", "night", True, Decimal("25"), Decimal("75"), True),
            ("O2", "day", True, Decimal("0"), Decimal("100"), True),
        ]


@pytest.mark.skipif(not (RAW / "orders.csv").exists(), reason="Official dataset not distributed with repo")
def test_real_dataset_independent_reconciliation():
    # Independent implementation: Python CSV, store dimension for canonical cities,
    # datetime parsing, and sets/dictionaries keyed by order ID.
    with (RAW / "stores.csv").open() as f:
        canonical = {r["store_id"]: r["city"] for r in csv.DictReader(f)}
    events = {}
    raw_count = utc_count = 0
    with (RAW / "orders.csv").open() as f:
        for row in csv.DictReader(f):
            raw_count += 1
            ts = datetime.fromisoformat(row["created_at"].removesuffix("Z"))
            if row["created_at"].endswith("Z"):
                utc_count += 1
                ts += timedelta(hours=5, minutes=30)
            event_id = row["order_id"]
            event = (canonical[row["store_id"]], ts, row["status"], row["is_test"], Decimal(row["gmv"]))
            if event_id in events:
                assert events[event_id] == event
            events[event_id] = event
    delivered = {k: v for k, v in events.items() if v[2] == "DELIVERED" and v[3] == "False"}
    refunds = {k.removesuffix("-R"): -v[4] for k,v in events.items() if v[2]=="REFUNDED" and v[3]=="False"}
    assert refunds.keys() <= delivered.keys()
    with duckdb.connect() as conn:
        load(conn)
        result = audit(conn)
        assert result["raw_rows"] == raw_count
        assert result["raw_utc_rows"] == utc_count
        assert result["all_duplicates"] == raw_count - len(events)
        assert result["clean_delivered_rows"] == len(delivered)
        assert conn.execute("SELECT sum(net_gmv) FROM delivered_orders").fetchone()[0] == sum(v[4] for v in delivered.values()) - sum(refunds.values())
        expected_night_launch = sum(v[1] >= datetime(2026,9,28) and v[1].hour < 4 for v in delivered.values())
        assert conn.execute("SELECT count(*) FROM delivered_orders WHERE since_launch AND hour_band='night'").fetchone()[0] == expected_night_launch
