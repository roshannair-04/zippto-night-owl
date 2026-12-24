from pathlib import Path
import json
import pandas as pd
import numpy as np
import pytest
from src.forecast import forecast, predict
from dashboard.ask_data import answer

ROOT=Path(__file__).resolve().parents[1]; ASSETS=ROOT/"dashboard/assets"


def test_forecast_chronology_and_valid_ranges():
    d=pd.date_range("2026-09-28",periods=56)
    v=np.arange(56)+500
    a=forecast(v,d)
    assert a["weekly"][0]["week_start"]=="2026-11-23"
    assert a["weekly"][-1]["week_start"]=="2026-12-14"
    assert len(a["daily"])==28
    assert all(x["low80"]<=x["orders"]<=x["high80"] for x in a["weekly"])
    assert a["scenario_total_low80"]<=a["total_forecast"]<=a["scenario_total_high80"]
    v[-14:]+=300
    b=forecast(v,d)
    assert a["validation"]==b["validation"]  # final holdout cannot influence model selection
    assert a["model"]==b["model"]


def test_verified_chat_answers():
    metrics=pd.read_csv(ASSETS/"dashboard_metrics.csv")
    e=json.loads((ASSETS/"experiment.json").read_text())
    f=json.loads((ASSETS/"forecast.json").read_text())
    q=json.loads((ASSETS/"data_quality.json").read_text())
    def ask(text):return answer(text,metrics,e,f,q)
    for question,expected in [
        ("How many delivered orders after cleaning all 16 weeks?","316,981"),
        ("Rank net GMV by city","32,123,771.74"),
        ("What share of orders are night orders?","16.89%"),
        ("Compare night and day AOV","475.08"),
        ("Compare night and day on-time delivery","80.31%"),
        ("Compare day and night margin per order","21.52"),
        ("Which city has the most negative night margin?","Hyderabad"),
        ("Night repeat rate","85.72%"),
        ("Night and day refund rate","2.72%"),
        ("Duplicate orders removed","3,702"),
        ("How many raw rows have UTC timestamps?","102,224"),
        ("Free delivery vs control frequency lift","14.85%"),
        ("Night demand forecast","14,210"),
        ("What is Hyderabad's night margin?","52.14"),
        ("Week 1 night orders in Mumbai","Delivered orders"),
        ("Write code for a rocket","cannot query arbitrary"),
    ]:
        assert expected in ask(question),(question,ask(question))
    assert "one city at a time" in ask("Compare Mumbai and Hyderabad")
    assert "between 1 and 8" in ask("Week 99 night orders")


def test_chat_ui():
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_file(str(ROOT/"dashboard/app.py"),default_timeout=30).run()
    assert not at.exception
    at.chat_input[0].set_value("Night repeat rate").run()
    assert not at.exception
    assert any("85.72%" in m.value for m in at.markdown)
