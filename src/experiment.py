"""Customer-level intention-to-treat experiment with robust ratio uncertainty."""
import json
import math
import duckdb
import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from src.cleaning import ROOT, OUT, load, validate
from src.economics import build_economics, check_economics


def contrast(control, treatment, control_value=None, treatment_value=None):
    """Welch interval for independent user-level means or centered influence scores."""
    a, b = np.asarray(control, dtype=float), np.asarray(treatment, dtype=float)
    ac = float(a.mean() if control_value is None else control_value)
    bt = float(b.mean() if treatment_value is None else treatment_value)
    av, bv = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    se = math.sqrt(av+bv)
    diff = bt-ac
    if se == 0:
        return dict(control=ac, free_delivery=bt, difference=diff, ci_low=diff,
                    ci_high=diff, p_value=1.0 if diff==0 else 0.0)
    df = (av+bv)**2 / (av**2/(len(a)-1)+bv**2/(len(b)-1))
    critical = stats.t.ppf(.975, df)
    return dict(control=ac, free_delivery=bt, difference=diff, ci_low=diff-critical*se,
                ci_high=diff+critical*se, p_value=float(2*stats.t.sf(abs(diff/se),df)))


def ratio_influence(num, den):
    """Ratio of totals, with a user-level delta-method influence function."""
    x, n = np.asarray(num,dtype=float), np.asarray(den,dtype=float)
    r = x.sum()/n.sum()
    return float(r), (x-r*n)/n.mean()


def ratio_contrast(control, treatment, numerator, denominator):
    ac, a = ratio_influence(control[numerator], control[denominator])
    bt, b = ratio_influence(treatment[numerator], treatment[denominator])
    return contrast(a,b,ac,bt)


def build_experiment(conn):
    conn.execute((ROOT / "sql/experiment.sql").read_text())
    assert conn.execute("SELECT count(*)=(SELECT count(*) FROM experiment_assignment) AND count(*)=count(DISTINCT customer_id) FROM experiment_users").fetchone()[0]
    assert conn.execute("SELECT count(*)=8*(SELECT count(*) FROM experiment_users) FROM experiment_user_weeks").fetchone()[0]


def analyze(conn):
    u = conn.execute("SELECT * FROM experiment_users").df()
    control, treatment = [u[u.experiment_group==g] for g in ["control","free_delivery"]]
    a,b = len(control),len(treatment)
    srm = stats.chisquare([a,b],[len(u)/2]*2)
    city_counts = u.groupby(["city","experiment_group"]).size().unstack(fill_value=0)
    city_test = stats.chi2_contingency(city_counts)
    balance = []
    for metric in ["tenure_days","pre_orders","pre_gmv"]:
        x,y = control[metric].to_numpy(), treatment[metric].to_numpy()
        result=contrast(x,y)
        sd=math.sqrt((x.var(ddof=1)+y.var(ddof=1))/2)
        result.update(metric=metric,standardized_difference=result["difference"]/sd if sd else 0)
        balance.append(result)
    for city in city_counts.index:
        x=(control.city==city).astype(float); y=(treatment.city==city).astype(float)
        result=contrast(x,y)
        sd=math.sqrt((x.var(ddof=1)+y.var(ddof=1))/2)
        result.update(metric=f"city: {city}",standardized_difference=result["difference"]/sd if sd else 0)
        balance.append(result)

    metrics=[]
    for name,col in [("Night conversion","night_conversion"),("Night orders / assigned user","night_orders"),
                     ("Night variable margin / assigned user","night_variable_margin"),
                     ("Night allocated margin / assigned user","night_allocated_margin"),
                     ("Day orders / assigned user","day_orders"),
                     ("All-hours variable margin / assigned user","all_variable_margin")]:
        metrics.append(dict(metric=name,**contrast(control[col],treatment[col])))
    for name,col in [("Night AOV","night_gmv"),("Night variable margin / order","night_variable_margin"),
                     ("Night allocated margin / order","night_allocated_margin")]:
        metrics.append(dict(metric=name,**ratio_contrast(control,treatment,col,"night_orders")))
    # Multiple-outcome adjustment across the reported experiment metrics.
    for row,p in zip(metrics,multipletests([r["p_value"] for r in metrics],method="holm")[1]):
        row["holm_p_value"]=float(p)
    freq=metrics[1]
    freq["relative_lift_pct"]=100*(freq["free_delivery"]/freq["control"]-1)

    w=conn.execute("SELECT * FROM experiment_user_weeks ORDER BY week_start,customer_id").df()
    weekly=[]
    for week,frame in w.groupby("week_start",sort=True):
        c,t=[frame.loc[frame.experiment_group==g,"night_orders"] for g in ["control","free_delivery"]]
        row=contrast(c,t)
        row.update(week=str(week.date()),relative_lift_pct=100*(row["free_delivery"]/row["control"]-1))
        weekly.append(row)
    for row,p in zip(weekly,multipletests([r["p_value"] for r in weekly],method="holm")[1]):
        row["holm_p_value"]=float(p)
    wide=w.pivot(index=["customer_id","experiment_group"],columns="week_start",values="night_orders")
    # Within-user change from weeks 1–2 to 7–8 avoids treating repeated customer observations as independent.
    change=wide.iloc[:,-2:].mean(axis=1)-wide.iloc[:,:2].mean(axis=1)
    novelty=contrast(change.xs("control",level="experiment_group"),change.xs("free_delivery",level="experiment_group"))
    fee_rows=conn.execute("""SELECT experiment_group, count(*) AS orders, min(delivery_fee),max(delivery_fee),
        count(*) FILTER(WHERE (experiment_group='free_delivery' AND delivery_fee<>0) OR
        (experiment_group='control' AND delivery_fee=0)) AS violations
        FROM order_economics WHERE since_launch AND hour_band='night' GROUP BY 1 ORDER BY 1""").fetchall()
    descriptive=conn.execute("""SELECT CASE WHEN night_orders>0 THEN 'night adopters' ELSE 'non-adopters' END cohort,
        count(*) customers, avg(pre_orders) pre_day_orders, avg(day_orders) post_day_orders,
        avg(day_orders-pre_orders) day_order_change FROM experiment_users GROUP BY 1 ORDER BY 1""").fetchall()
    fixed=conn.execute("SELECT count(*) FILTER (WHERE night_orders=0),sum(night_store_cost) FROM store_nights").fetchone()
    return {
        "assignment":{"control":a,"free_delivery":b,"srm_p":float(srm.pvalue),"city_balance_p":float(city_test.pvalue)},
        "balance":balance,"metrics":metrics,"weekly":weekly,"novelty":novelty,
        "fee_compliance":[dict(zip(["group","orders","min_fee","max_fee","violations"],r)) for r in fee_rows],
        "daytime_cohorts":[dict(zip(["cohort","customers","pre_day_orders","post_day_orders","day_order_change"],r)) for r in descriptive],
        "empty_store_nights":fixed[0],"total_night_store_cost":float(fixed[1]),
    }


def report(r):
    a=r["assignment"]
    def fmt(x): return f"{x:.4f}"
    def p(x): return "&lt;1e-300" if x==0 else f"{x:.3g}"
    lines=["# M4 — Free-delivery experiment","",
        "Randomized unit: customer; treatment is assignment to free overnight delivery. Window: 28 Sep–22 Nov 2026 IST. All assigned users included (intention to treat). Conversion means at least one delivered night order; no sessions or app visits are supplied.","",
        "## Randomisation and integrity","",
        f"- Control: {a['control']:,}; free delivery: {a['free_delivery']:,}. 50:50 sample ratio mismatch test: p={p(a['srm_p'])}.",
        f"- City distribution chi-square test: p={p(a['city_balance_p'])}.", "",
        "| Baseline metric | Control | Free delivery | Standardized difference | p |","|---|---:|---:|---:|---:|"]
    for x in r["balance"]:
        lines.append(f"| {x['metric']} | {fmt(x['control'])} | {fmt(x['free_delivery'])} | {fmt(x['standardized_difference'])} | {p(x['p_value'])} |")
    lines += ["","Balance checks are diagnostics, not proof of randomization. Standardized differences describe magnitude; p-values are unadjusted. Tenure differs by about 3 days and is statistically significant, but the standardized difference is small (about 0.026 SD). Baseline order frequency and GMV show no meaningful imbalance.","",
              "| Group | Night orders | Min/max fee | Violations |","|---|---:|---:|---:|"]
    for x in r["fee_compliance"]:
        lines.append(f"| {x['group']} | {x['orders']:,} | ₹{x['min_fee']} / ₹{x['max_fee']} | {x['violations']} |")
    lines += ["","## Outcomes","",
        "Difference = free delivery − control. Conversion is a fraction (multiply by 100 for percentage points). Monetary values are INR. 95% intervals and two-sided Welch tests are calculated at the assigned customer level; order-level ratios use user-cluster delta-method influence values, not independent orders. Holm-adjusted p-values account for the nine reported outcomes. CIs are individual, not simultaneous.","",
        "| Metric | Control | Free delivery | Difference | 95% CI | p | Holm p |","|---|---:|---:|---:|---|---:|---:|"]
    for x in r["metrics"]:
        lines.append(f"| {x['metric']} | {fmt(x['control'])} | {fmt(x['free_delivery'])} | {fmt(x['difference'])} | [{fmt(x['ci_low'])}, {fmt(x['ci_high'])}] | {p(x['p_value'])} | {p(x['holm_p_value'])} |")
    lines += ["",f"Night frequency relative lift: **{r['metrics'][1]['relative_lift_pct']:.2f}%**.","",
              "Variable margin excludes fixed overnight store cost; it is the more direct incremental metric if operating hours remain unchanged. Allocated margin includes the observed per-store-night order share of the common fixed cost. Group allocation depends on both arms' demand, so treat allocated-margin CIs as descriptive conditional on observed allocations, not independent causal fixed-cost estimates. There are zero empty store-nights in this extract; an empty store-night has no attributable customer and remains a common fixed cost, not an arm-specific outcome. AOV and per-order margin are order-weighted ratios conditional on realized demand; treatment changes who orders, so they are not pure same-user causal effects. The user-level variable margin includes zero-order customers and preserves the randomized denominator.","",
              "## Novelty effect","",
              "| Week start | Control orders/user | Free orders/user | Difference | 95% CI | Relative lift | Holm p (8 weeks) |","|---|---:|---:|---:|---|---:|---:|"]
    for x in r["weekly"]:
        lines.append(f"| {x['week']} | {fmt(x['control'])} | {fmt(x['free_delivery'])} | {fmt(x['difference'])} | [{fmt(x['ci_low'])}, {fmt(x['ci_high'])}] | {x['relative_lift_pct']:.2f}% | {p(x['holm_p_value'])} |")
    n=r["novelty"]
    lines += ["",f"Exploratory first-two vs last-two week comparison: free minus control change in weekly orders/user = {fmt(n['difference'])}, 95% CI [{fmt(n['ci_low'])}, {fmt(n['ci_high'])}], p={p(n['p_value'])}. This uses paired within-user changes and tests whether the lift attenuates, rather than testing separate significance by week. It does not prove a long-term habit.","",
              "## Bonus — Daytime behavior","",
              "| Observational cohort | Users | Pre-launch day orders/user | Post-launch day orders/user | Change |","|---|---:|---:|---:|---:|"]
    for x in r["daytime_cohorts"]:
        lines.append(f"| {x['cohort']} | {x['customers']:,} | {fmt(x['pre_day_orders'])} | {fmt(x['post_day_orders'])} | {fmt(x['day_order_change'])} |")
    lines += ["","Night adoption is a post-treatment behavior: these cohort comparisons are descriptive and subject to selection bias. The randomized daytime orders/user contrast above instead estimates the effect of eligibility for free night delivery on daytime frequency.","",
              "## Interpretation","",
              "Free delivery raises night orders per assigned user, but the test does not establish a conversion increase or an AOV change. The variable margin per assigned user falls significantly: extra demand does not compensate for foregone delivery fees. The all-hours variable-margin difference is not significant after Holm correction. The week-one lift attenuates toward zero by week eight; do not extrapolate early lift as durable growth. The randomized daytime effect is not significant; the descriptive adopter/non-adopter comparison also does not establish daytime spillover.","",
              "## Risks","",
              "- Eight weeks is short; novelty, holidays and seasonality may limit generalizability.",
              "- Delivery completion is the available outcome, not visit-to-order conversion or independently observed customer habit.",
              "- Shared stores and riders mean interference between users is possible; standard errors assume independent customers. No separate no-night-launch randomized arm exists.",
              "- This is the effect of free-delivery eligibility, not the effect of launching night operations. No claim of incremental long-term retention or causal adoption difference is warranted.",
              "- Refund-adjusted accounting and capacity changes could affect economics. The primary analysis uses the supplied cost sheet.",
              "", "Reproduce with `python -m src.experiment`; see `sql/experiment.sql` and `src/experiment.py`."]
    return "\n".join(lines)+"\n"


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    with duckdb.connect() as conn:
        load(conn); validate(conn); build_economics(conn); check_economics(conn); build_experiment(conn)
        result=analyze(conn)
        (OUT/"experiment.json").write_text(json.dumps(result,indent=2,default=str)+"\n")
        (ROOT/"reports/experiment.md").write_text(report(result))
        print(report(result))


if __name__=="__main__":
    main()
