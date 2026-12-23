from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/"dashboard/assets"


def test_dashboard_aggregates():
    df=pd.read_csv(ASSETS/"dashboard_metrics.csv")
    assert not {"customer_id","order_id","rider_id"} & set(df.columns)
    assert not df.duplicated(["scope","band","week","arm"]).any()
    def one(band):
        return df[(df.scope=="all")&(df.band==band)&(df.week=="all")&(df.arm=="all")].iloc[0]
    n=one("night")
    assert n.orders==29343
    assert n.repeat_customers==7687
    assert n.unique_customers==8968
    assert n.total_margin/n.orders==pytest.approx(-21.5218,abs=.0001)
    assert n.store_cost==pytest.approx(2060800)
    assert one("day").orders==144383
    assert one("all").orders==173726


def test_streamlit_default_and_filtered_views():
    at=AppTest.from_file(str(ROOT/"dashboard/app.py"),default_timeout=30).run()
    assert not at.exception
    assert at.metric[0].value=="173,726"
    at.selectbox[2].select("night").run()
    assert not at.exception
    assert at.metric[0].value=="29,343"
    assert at.metric[3].value=="−₹21.52"
    assert at.metric[4].value=="85.72%"
    at.selectbox[0].select("Hyderabad").run()
    assert not at.exception
    assert at.metric[3].value=="−₹52.14"
    at.selectbox[1].select("SHYD00").run()
    assert not at.exception
    at.selectbox[3].select("2026-09-28").run()
    at.selectbox[4].select("free_delivery").run()
    assert not at.exception
