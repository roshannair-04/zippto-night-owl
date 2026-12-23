import json
from decimal import Decimal
import csv

import duckdb
import pytest

from src.cleaning import RAW, load, validate
from src.economics import build_economics, check_economics, questions


def test_empty_store_nights_are_charged(tmp_path):
    (tmp_path / "cost_sheet.json").write_text(json.dumps({
        "gross_margin_on_goods": 0.22,
        "packaging_cost_per_order": 7,
        "night_store_cost_per_store_per_night_inr": 2300,
    }))
    (tmp_path / "cost_rider_by_hour.csv").write_text("hour,rider_cost_per_order\n"+"".join(f"{h},58\n" for h in range(24)))
    with duckdb.connect() as conn:
        conn.execute("CREATE TABLE stores AS SELECT 'S1' store_id,'Bengaluru' city,true night_enabled")
        conn.execute("""CREATE TABLE delivered_orders AS
            SELECT 'S1' store_id,'Bengaluru' city,DATE '2026-09-28' order_date,
                DATE '2026-09-28' week_start,'night' hour_band,1 hour_ist,'control' experiment_group,
                true since_launch,100::DECIMAL(18,2) gmv,10::DECIMAL(18,2) discount,
                15::DECIMAL(18,2) delivery_fee,5::DECIMAL(18,2) refund_gmv,95::DECIMAL(18,2) net_gmv""")
        build_economics(conn, tmp_path)
        check_economics(conn)
        assert conn.execute("SELECT count(*) FROM store_nights WHERE night_orders=0").fetchone()[0] == 55
        assert conn.execute("SELECT sum(store_cost) FROM margin_ledger").fetchone()[0] == 56*2300
        margin = conn.execute("SELECT margin_per_order FROM margin_by_city_band").fetchone()[0]
        assert margin == pytest.approx(0.22*(100-10)+15-58-7-56*2300)


@pytest.mark.skipif(not (RAW / "orders.csv").exists(), reason="Official dataset not distributed with repo")
def test_cost_reconciliation_independent():
    with duckdb.connect() as conn:
        load(conn)
        validate(conn)
        build_economics(conn)
        check_economics(conn)
        config = json.loads((RAW / "cost_sheet.json").read_text(), parse_float=Decimal)
        with (RAW / "cost_rider_by_hour.csv").open() as f:
            rates = {int(r["hour"]):Decimal(r["rider_cost_per_order"]) for r in csv.DictReader(f)}
        counts = {"night":0,"day":0}
        totals = {"night":Decimal(0),"day":Decimal(0)}
        for band,gmv,discount,fee,hour in conn.execute("SELECT hour_band,gmv,discount,delivery_fee,hour_ist FROM delivered_orders WHERE since_launch").fetchall():
            counts[band]+=1
            totals[band]+=config["gross_margin_on_goods"]*(gmv-discount)+fee-rates[hour]-config["packaging_cost_per_order"]
        with (RAW / "stores.csv").open() as f:
            enabled = sum(r["night_enabled"]=="True" for r in csv.DictReader(f))
        totals["night"]-=56*enabled*config["night_store_cost_per_store_per_night_inr"]
        for band,n,margin in conn.execute("SELECT hour_band,sum(orders),sum(contribution_margin) FROM margin_ledger GROUP BY 1").fetchall():
            assert n==counts[band]
            assert margin==pytest.approx(float(totals[band]),abs=0.0001)
        results = questions(conn)
        assert len(results)==12
        groups = results[-1]["answers"]
        assert sum(x["assigned_users"] for x in groups)==42000
        assert sum(x["night_orders"] for x in groups)==counts["night"]
