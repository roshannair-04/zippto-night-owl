import numpy as np
import pytest
from scipy.stats import ttest_ind
import duckdb

from src.cleaning import RAW, load
from src.economics import build_economics
from src.experiment import contrast, ratio_influence, build_experiment, analyze


def test_welch_difference_and_p_value():
    a=np.array([0,0,1,2,3,4])
    b=np.array([0,1,2,3,4,5,6])
    result=contrast(a,b)
    assert result["difference"]==pytest.approx(b.mean()-a.mean())
    assert result["p_value"]==pytest.approx(ttest_ind(a,b,equal_var=False).pvalue)
    assert result["ci_low"]<result["difference"]<result["ci_high"]


def test_ratio_weights_orders_and_includes_non_orderers():
    numerator=np.array([0,400,100])
    denominator=np.array([0,4,1])
    ratio,influence=ratio_influence(numerator,denominator)
    assert ratio==100
    assert len(influence)==3
    assert influence.mean()==pytest.approx(0)
    ratio,_=ratio_influence([0,400,300],[0,4,1])
    assert ratio==140  # not mean of purchaser-specific AOVs (200)


@pytest.mark.skipif(not (RAW/"orders.csv").exists(),reason="Official dataset not distributed")
def test_experiment_matches_assignment_and_weekly_results():
    with duckdb.connect() as conn:
        load(conn); build_economics(conn); build_experiment(conn)
        r=analyze(conn)
        assert r["assignment"]["control"]+r["assignment"]["free_delivery"]==42000
        assert conn.execute("SELECT count(*) FROM experiment_users WHERE night_orders=0").fetchone()[0]==42000-8968
        for group in ["control","free_delivery"]:
            assert sum(x[group] for x in r["weekly"])==pytest.approx(r["metrics"][1][group])
        assert r["metrics"][1]["relative_lift_pct"]==pytest.approx(14.855,abs=.001)
        assert all(x["violations"]==0 for x in r["fee_compliance"])
        assert r["novelty"]["ci_high"]<0
        assert r["empty_store_nights"]==0
