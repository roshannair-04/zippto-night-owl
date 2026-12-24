"""Constrained natural-language analytics: only verified aggregate data, no LLM or arbitrary SQL."""
import re
import pandas as pd

CITIES={"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru","mumbai":"Mumbai",
        "bombay":"Mumbai","gurugram":"Gurugram","gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
SOURCE="Source: [verified SQL and answer table](https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/answers.md)."


def money(v): return f"{'−' if v<0 else ''}₹{abs(v):,.2f}"


def answer(question, metrics, experiment, forecast, quality):
    q=question.lower().strip()
    if not q: return "Ask a question about the verified night-delivery dataset."
    if re.search(r"\b(forecast|predict|prediction|next four weeks|next 4 weeks)\b",q):
        if any(re.search(rf"\b{a}\b",q) for a in CITIES) or re.search(r"\b(control|free delivery|free-delivery|daytime)\b",q):
            return "The forecast is available only for all-city night demand under the observed policy mix."
        return (f"Four-week night forecast (23 Nov–20 Dec): **{forecast['total_forecast']:,} orders**. "
                f"Approximate 80% scenario range {forecast['scenario_total_low80']:,}–{forecast['scenario_total_high80']:,}. "
                f"Final 14-day holdout WAPE: {forecast['holdout']['wape_pct']:.2f}%. The model assumes the observed footprint and fee mix remain stable. "
                "See [forecast methodology](https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/forecast.md).")
    if re.search(r"\b(duplicate|duplicates|utc|timestamp|test order|test orders|cleaning|data quality)\b",q):
        if any(re.search(rf"\b{a}\b",q) for a in CITIES): return "Cleaning diagnostics are available globally, not by city."
        return (f"Raw rows: {quality['raw_rows']:,}; **duplicates removed: {quality['all_duplicates']:,}** "
                f"({quality['exact_duplicates']:,} exact and {quality['normalized_additional_duplicates']:,} additional after normalization). "
                f"Raw UTC rows: {quality['raw_utc_rows']:,}; unique test events excluded: {quality['unique_test_rows']:,}; "
                f"clean delivered orders: {quality['clean_delivered_rows']:,}. [Data quality audit](https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/data_quality.md)")
    if re.search(r"\b(16 weeks|all time|all 16|entire dataset|after cleaning|cleaned delivered orders)\b",q):
        if re.search(r"\b(order|orders|delivered)\b",q) and not any(re.search(rf"\b{a}\b",q) for a in CITIES):
            return f"Across all 16 weeks, **{quality['clean_delivered_rows']:,} valid delivered orders**. {SOURCE}"
        return "The all-16-week view supports only the global cleaned order count. Other operational metrics cover the eight post-launch weeks."
    city_hits={v for a,v in CITIES.items() if re.search(rf"\b{a}\b",q)}
    if len(city_hits)>1: return "Please ask about one city at a time, or ask for a ranking across all cities."
    scope="city:"+next(iter(city_hits)) if city_hits else "all"
    week="all"
    weeks=sorted(metrics.loc[metrics.week!="all","week"].unique())
    match=re.search(r"\b(?:week|w)\s*(\d+)\b",q)
    date=re.search(r"\b2026-\d{2}-\d{2}\b",q)
    if match:
        index=int(match.group(1))
        if not 1<=index<=8: return "Week must be between 1 and 8."
        week=weeks[index-1]
    if date:
        if date.group() not in weeks: return "Use a Monday week-start date from 2026-09-28 to 2026-11-16."
        week=date.group()
    if re.search(r"\b(yesterday|today|last month|last year|tomorrow|2027|september|october|november|december)\b",q) and not date and not match:
        return "The historical query window is 28 Sep–22 Nov 2026; specify week 1–8 or a Monday in ISO YYYY-MM-DD format."
    night=bool(re.search(r"\b(night|overnight|late night|nighttime)\b",q))
    day=bool(re.search(r"\b(day|daytime)\b",q))
    band="night" if night and not day else "day" if day and not night else "all"
    both_bands=night and day
    control=bool(re.search(r"\bcontrol\b",q))
    free=bool(re.search(r"\b(free delivery|free-delivery|free_delivery|fee waiver)\b",q))
    arm="control" if control and not free else "free_delivery" if free and not control else "all"
    if re.search(r"\b(experiment|lift|significance|significant|conversion|novelty|habit|spillover)\b",q) or (control and free):
        if scope!="all" or week!="all": return "The experiment readout uses the full randomized sample, across all four cities and eight launch weeks."
        es={x["metric"]:x for x in experiment["metrics"]}
        f=es["Night orders / assigned user"]; c=es["Night conversion"]; m=es["Night variable margin / assigned user"]
        return (f"Free delivery vs control: night frequency **{f['relative_lift_pct']:.2f}% higher** "
                f"({f['free_delivery']:.4f} vs {f['control']:.4f} orders/assigned user; difference 95% CI [{f['ci_low']:.4f}, {f['ci_high']:.4f}]). "
                f"Conversion difference {100*c['difference']:+.2f} pp (not significant); night variable margin/user changed by {money(m['difference'])}. "
                f"Weekly lift fell from {experiment['weekly'][0]['relative_lift_pct']:.2f}% to {experiment['weekly'][-1]['relative_lift_pct']:.2f}%. "
                "[Experiment report](https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/experiment.md)")
    if re.search(r"\b(why|recommend|decision|cfo)\b",q) and ("night" in q or "margin" in q):
        if scope!="all" or week!="all" or arm!="all":return "For the decision rationale, ask about the overall night-delivery policy. For a specific city or week, ask margin per order."
        r=metrics[(metrics.scope=="all")&(metrics.band=="night")&(metrics.week=="all")&(metrics.arm=="all")].iloc[0]
        return (f"Night contribution is **{money(r.total_margin/r.orders)} per order**. Before fixed store costs, margin is "
                f"{money((r.total_margin+r.store_cost)/r.orders)} per order; night store operating costs add {money(r.store_cost/r.orders)} per order. "
                "Pause blanket free delivery and expansion; test a more targeted pilot. This is a contribution-margin decision, not proof that the night service itself cannot build habits. "
                "[CFO memo](https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/cfo_memo.pdf)")
    if re.search(r"\b(share|proportion|percentage)\b",q) and night and "order" in q:
        def get(b):
            x=metrics[(metrics.scope==scope)&(metrics.band==b)&(metrics.week==week)&(metrics.arm==arm)]
            return float(x.iloc[0].orders) if len(x) else 0
        n,t=get("night"),get("all")
        return f"Night share: **{100*n/t:.2f}%** ({int(n):,} / {int(t):,} delivered orders), {scope.replace('city:','')}, {week}, {arm}. {SOURCE}" if t else "No orders in this slice."
    if "margin" in q or "profit" in q or "loss" in q:
        col="total_margin" if re.search(r"\b(total|overall loss|total loss)\b",q) and not re.search(r"\b(each|per order|per-order)\b",q) else "margin"
    elif re.search(r"\b(aov|average order value|average basket)\b",q):col="aov"
    elif re.search(r"\b(on.time|ontime|punctuality)\b",q):col="on_time"
    elif "repeat" in q:col="repeat"
    elif "refund" in q:col="refund_rate"
    elif re.search(r"\bnet gmv\b",q):col="net_gmv"
    elif re.search(r"\b(gmv|gross merchandise value)\b",q):col="gmv"
    elif re.search(r"\b(order|orders|demand|volume)\b",q):col="orders"
    else:return "I can answer questions about delivered orders, GMV, AOV, margin, repeat rate, on-time delivery, refunds, the experiment, cleaning or forecast. I cannot query arbitrary data or invent figures."
    def value(row):
        n=float(row.orders)
        return {"margin":row.total_margin/n if n else float("nan"),"total_margin":row.total_margin,"aov":row.gmv/n if n else float("nan"),
                "on_time":100*row.on_time_orders/n if n else float("nan"),"repeat":100*row.repeat_customers/row.unique_customers if row.unique_customers else float("nan"),
                "refund_rate":100*row.refund_gmv/row.gmv if row.gmv else float("nan"),"net_gmv":row.net_gmv,"gmv":row.gmv,"orders":n}[col]
    def display(v):
        if pd.isna(v):return "undefined (zero denominator)"
        if col=="orders":return f"{v:,.0f}"
        if col in ("on_time","repeat","refund_rate"):return f"{v:.2f}%"
        return money(v)
    label={"margin":"Contribution margin/order","total_margin":"Total contribution","aov":"Gross AOV","on_time":"On-time delivery","repeat":"Repeat rate",
           "refund_rate":"Refunded GMV/GMV","net_gmv":"Net GMV","gmv":"Gross GMV","orders":"Delivered orders"}[col]
    ranking=bool(re.search(r"\b(rank|ranking|highest|lowest|worst|best|most negative|by city|which city)\b",q))
    if ranking:
        if scope!="all" or both_bands:return "For city rankings, request all cities and one hour band or all hours."
        subset=metrics[(metrics.scope.str.startswith("city:"))&(metrics.band==band)&(metrics.week==week)&(metrics.arm==arm)]
        items=[(r.scope.split(":")[1],value(r)) for _,r in subset.iterrows()]
        items=sorted(items,key=lambda x:x[1],reverse=not bool(re.search(r"\b(worst|lowest|most negative)\b",q)))
        text="\n".join(f"{i+1}. {name}: **{display(v)}**" for i,(name,v) in enumerate(items))
        return f"{label} ranking · {band} · {week} · {arm}\n\n{text}\n\n{SOURCE}" if items else "No matching aggregate."
    bands=["day","night"] if both_bands else [band]
    parts=[]
    for b in bands:
        subset=metrics[(metrics.scope==scope)&(metrics.band==b)&(metrics.week==week)&(metrics.arm==arm)]
        if len(subset):parts.append(f"{b.title()}: **{display(value(subset.iloc[0]))}**")
    if not parts:return "No matching aggregate for this filter combination."
    return f"{label} · {scope.replace('city:','')} · {week} · {arm}\n\n"+"; ".join(parts)+f".\n\n{SOURCE}"
