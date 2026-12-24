"""Four-week forecast of nightly demand, with chronological backtesting."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import duckdb
from src.cleaning import ROOT, load, validate

MODELS=("recent_14_day_mean","weekday_mean_last_4_weeks","seasonal_naive")


def predict(history, periods, model):
    values=np.asarray(history,dtype=float)
    if len(values)<14: raise ValueError("At least 14 historical days required")
    if model=="recent_14_day_mean":
        return np.full(periods,values[-14:].mean())
    if model=="seasonal_naive":
        return np.resize(values[-7:],periods)
    if model=="weekday_mean_last_4_weeks":
        usable=values[-min(4,len(values)//7)*7:].reshape(-1,7)
        return np.resize(usable.mean(axis=0),periods)
    raise ValueError(f"Unknown model {model}")


def scores(actual,prediction):
    actual,prediction=np.asarray(actual),np.asarray(prediction)
    error=actual-prediction
    return {"mae":float(np.abs(error).mean()),"rmse":float(np.sqrt(np.mean(error**2))),
        "wape_pct":float(100*np.abs(error).sum()/actual.sum())}


def forecast(values,dates):
    values=np.asarray(values,dtype=float)
    assert len(values)==56 and len(dates)==56
    # Model selection uses pre-holdout data only: three seven-day rolling-origin folds.
    folds=(21,28,35)
    validation={}
    for model in MODELS:
        errors=[]; actual=[]; estimates=[]
        for origin in folds:
            p=predict(values[:origin],7,model)
            actual.extend(values[origin:origin+7]); estimates.extend(p)
            errors.extend(values[origin:origin+7]-p)
        validation[model]=scores(actual,estimates)
    selected=min(MODELS,key=lambda m:validation[m]["mae"])
    # A separate 14-day final holdout (no re-selection).
    holdout=predict(values[:42],14,selected)
    holdout_scores=scores(values[42:],holdout)
    residual_blocks=[]
    for origin in folds:
        residual_blocks.append(values[origin:origin+7]-predict(values[:origin],7,selected))
    residual_blocks.extend((values[42:]-holdout).reshape(2,7))
    prediction=predict(values,28,selected)
    rng=np.random.default_rng(42)
    residuals=np.asarray(residual_blocks)
    residuals=residuals-residuals.mean()  # center error around the refitted point forecast
    # Empirical error scenarios preserve weekly residual dependence. Sparse data:
    # these are approximate 80% scenario ranges, not calibrated coverage guarantees.
    chosen=rng.integers(len(residuals),size=(10000,4))
    draws=np.maximum(0,prediction.reshape(1,4,7)+residuals[chosen])
    weeks=[]
    date=pd.Timestamp(dates[-1])+pd.Timedelta(days=1)
    for i in range(4):
        total=prediction[i*7:(i+1)*7].sum()
        lo,hi=np.quantile(draws[:,i,:].sum(axis=1),[.1,.9])
        weeks.append({"week_start":str((date+pd.Timedelta(days=7*i)).date()),"orders":round(float(total)),
                      "low80":round(float(min(lo,total))),"high80":round(float(max(hi,total)))})
    return {"model":selected,"validation":validation,"holdout":holdout_scores,
            "history":[{"date":str(pd.Timestamp(d).date()),"orders":int(v)} for d,v in zip(dates,values)],
            "daily":[{"date":str((date+pd.Timedelta(days=i)).date()),"orders":float(v)} for i,v in enumerate(prediction)],
            "weekly":weeks,"total_forecast":round(float(prediction.sum())),
            "scenario_total_low80":round(float(min(prediction.sum(),np.quantile(draws.sum(axis=(1,2)),.1)))),
            "scenario_total_high80":round(float(max(prediction.sum(),np.quantile(draws.sum(axis=(1,2)),.9))))}


def report(r):
    lines=["# Bonus — four-week night demand forecast","",
           "Target: delivered night orders across all cities, 23 Nov–20 Dec 2026 IST. Conditional on the observed operating footprint and fee experiment mix remaining stable. Not a forecast under the recommended new pricing policy.","",
           "56 daily observations; three chronological seven-day validation folds within days 1–42; final 14-day holdout used only for evaluation before refitting on all history.","",
           "| Model | Rolling MAE | RMSE | WAPE |","|---|---:|---:|---:|"]
    for m,x in r["validation"].items():
        lines.append(f"| {m} | {x['mae']:.2f} | {x['rmse']:.2f} | {x['wape_pct']:.2f}% |")
    h=r["holdout"]
    lines += ["",f"Selected by validation MAE: **{r['model']}**. Untouched 14-day holdout MAE {h['mae']:.2f}, RMSE {h['rmse']:.2f}, WAPE {h['wape_pct']:.2f}%.","",
              "| Week starting | Point forecast | Approx. 80% scenario range |","|---|---:|---:|"]
    for w in r["weekly"]:
        lines.append(f"| {w['week_start']} | {w['orders']:,} | {w['low80']:,}–{w['high80']:,} |")
    lines += ["",f"Four-week total: **{r['total_forecast']:,}** orders; empirical scenario range {r['scenario_total_low80']:,}–{r['scenario_total_high80']:,}.",
              "", "Range construction: seeded resampling of five centered seven-day residual blocks from chronological forecasts; 10th–90th percentiles, expanded if necessary to contain the point forecast. Weekly and total point forecasts are rounded independently. Only eight weeks of launch data, so the interval is an illustrative scenario range, not guaranteed calibrated coverage. No holiday, weather, advertising or policy covariates are available. Do not interpret this as a causal forecast after operational changes.",
              "", "Reproduce: `uv run python -m src.forecast`."]
    return "\n".join(lines)+"\n"


def main():
    with duckdb.connect() as c:
        load(c);validate(c)
        data=c.execute("""WITH cal AS (SELECT d::DATE d FROM generate_series(DATE '2026-09-28',DATE '2026-11-22',INTERVAL '1 day') t(d)),
          demand AS (SELECT order_date,count(*) n FROM delivered_orders WHERE since_launch AND hour_band='night' GROUP BY 1)
          SELECT cal.d,coalesce(demand.n,0) FROM cal LEFT JOIN demand ON cal.d=demand.order_date ORDER BY cal.d""").fetchall()
    r=forecast([x[1] for x in data],[x[0] for x in data])
    (ROOT/"dashboard/assets/forecast.json").write_text(json.dumps(r,indent=2)+"\n")
    (ROOT/"reports/forecast.md").write_text(report(r))
    print(report(r))


if __name__=="__main__":
    main()
