"""Zippto Night Owl — aggregate-only executive dashboard."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ask_data import answer as answer_data

ASSETS = Path(__file__).resolve().parent / "assets"
TEAL, RED, BLUE, MUTED = "#52D8C6", "#FA8A88", "#7BA7F7", "#A6B9C9"
st.set_page_config(page_title="Zippto | Night Owl", page_icon="🌙", layout="wide")


@st.cache_data
def load_data():
    return (pd.read_csv(ASSETS/"dashboard_metrics.csv"),
            pd.read_csv(ASSETS/"dashboard_hourly.csv"),
            pd.read_csv(ASSETS/"stores.csv"),
            json.loads((ASSETS/"experiment.json").read_text()))


def inr(value, decimals=0):
    return f"{'−' if value<0 else ''}₹{abs(value):,.{decimals}f}"


def div(n,d):
    return n/d if d else np.nan


def filtered(df, scope, band, week, arm):
    return df[(df.scope==scope)&(df.band==band)&(df.week==week)&(df.arm==arm)]


def styled(fig, height=320, ytitle=None):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#E5EDF3",size=13),
        margin=dict(l=6,r=10,t=15,b=26),height=height,
        legend=dict(orientation="h",y=1.13,x=0), yaxis_title=ytitle)
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#2C3A47",zerolinecolor="#A6B9C9")
    return fig


def margin_bar(labels, margins):
    colors=[TEAL if x>=0 else RED for x in margins]
    return styled(go.Figure(go.Bar(x=labels,y=margins,marker_color=colors,
        text=[inr(x,2) for x in margins],textposition="outside",cliponaxis=False,
        hovertemplate="%{x}<br>Margin/order: ₹%{y:,.2f}<extra></extra>")), ytitle="INR / order")


def main():
    metrics,hourly,stores,experiment=load_data()
    st.markdown("""<style>
        .block-container{max-width:1440px;padding-top:3.5rem;padding-bottom:2rem}
        [data-testid="stMetric"]{background:#17232E;border:1px solid #2C3A47;border-radius:12px;padding:15px 17px;min-height:108px}
        [data-testid="stMetricLabel"]{color:#B8C7D3}
        [data-testid="stMetricValue"]{font-size:clamp(1.15rem,2.1vw,1.75rem);white-space:normal;overflow-wrap:anywhere}
        h1{letter-spacing:-.035em}
        </style>""",unsafe_allow_html=True)
    st.caption("ZIPPTO  /  OPERATIONS INTELLIGENCE")
    st.title("Night Owl")
    st.markdown("Overnight delivery performance · 28 Sep – 22 Nov 2026 · IST")
    baseline=filtered(metrics,"all","night","all","all").iloc[0]
    st.caption(f"Across all cities: overnight margin {inr(baseline.total_margin/baseline.orders,2)}/order · total contribution {inr(baseline.total_margin)}.")
    cities=sorted(stores.city.unique())
    weeks=sorted(metrics.loc[metrics.week!="all","week"].unique())
    with st.sidebar:
        st.header("Explore")
        city=st.selectbox("City",["All cities"]+cities)
        available=stores.loc[stores.city==city,"store_id"].tolist() if city!="All cities" else stores.store_id.tolist()
        store=st.selectbox("Store drill-down",["All stores"]+available)
        band=st.selectbox("Hour band",["all","night","day"],format_func=lambda x:{"all":"All hours","night":"Night · 00:00–04:00","day":"Day · 04:00–24:00"}[x])
        week=st.selectbox("Week",["all"]+weeks,format_func=lambda x:"All 8 weeks" if x=="all" else f"Week {weeks.index(x)+1} · {x}")
        arm=st.selectbox("Experiment group",["all","control","free_delivery"],format_func=lambda x:{"all":"Both groups","control":"Control","free_delivery":"Free delivery"}[x])
        st.divider()
        st.caption("Delivered non-test orders only. All financial values in INR. Night store costs include every enabled store-night.")
        st.link_button("Methodology & SQL","https://github.com/roshannair-04/zippto-night-owl")
    scope=f"store:{store}" if store!="All stores" else f"city:{city}" if city!="All cities" else "all"
    selected=filtered(metrics,scope,band,week,arm)
    st.caption(f"Current view: {store if store!='All stores' else city} · {band.title()} · {'All weeks' if week=='all' else week} · {'Both groups' if arm=='all' else arm.replace('_',' ').title()}")
    if selected.empty:
        st.info("No delivered orders or allocated costs match this combination.")
    else:
        r=selected.iloc[0]
        n=int(r.orders)
        v=[("Orders",f"{n:,}"),("GMV",inr(r.gmv)),("AOV",inr(div(r.gmv,n),2) if n else "—"),
           ("Margin / order",inr(div(r.total_margin,n),2) if n else "—"),
           ("Repeat rate",f"{100*div(r.repeat_customers,r.unique_customers):.2f}%" if r.unique_customers else "—"),
           ("On-time",f"{100*div(r.on_time_orders,n):.2f}%" if n else "—")]
        for start in (0,3):
            for col,(name,value) in zip(st.columns(3),v[start:start+3]): col.metric(name,value)
        st.caption("Repeat rate: customers with ≥2 delivered orders in the exact selected slice / customers with ≥1. AOV uses gross GMV.")
        if band=="night" and n:
            if r.total_margin<0: st.warning(f"Overnight contribution loss: {inr(r.total_margin)} ({inr(r.total_margin/n,2)} per order).")
            else: st.success(f"Overnight contribution: {inr(r.total_margin)} ({inr(r.total_margin/n,2)} per order).")
    overview,testing,forecast_tab,chat_tab,details=st.tabs(["Operations","Free-delivery experiment","Demand forecast","Ask the data","Definitions & quality"])
    with overview:
        c1,c2=st.columns(2)
        with c1:
            st.subheader("Contribution margin by hour band")
            rows=metrics[(metrics.scope==scope)&(metrics.week==week)&(metrics.arm==arm)&(metrics.band.isin(["day","night"]))].copy()
            if band!="all": rows=rows[rows.band==band]
            rows=rows[rows.orders>0]
            if len(rows): st.plotly_chart(margin_bar(rows.band.str.title().tolist(),(rows.total_margin/rows.orders).tolist()),width="stretch")
            else: st.caption("No orders in this slice.")
        with c2:
            st.subheader("Margin by "+("store" if city!="All cities" and store=="All stores" else "city" if store=="All stores" else "hour"))
            if store=="All stores":
                keys=[f"city:{x}" for x in cities] if city=="All cities" else [f"store:{x}" for x in available]
                subset=metrics[metrics.scope.isin(keys)&(metrics.band==band)&(metrics.week==week)&(metrics.arm==arm)&(metrics.orders>0)].copy()
                subset["margin"]=subset.total_margin/subset.orders
                subset=subset.sort_values("margin")
                if len(subset): st.plotly_chart(margin_bar(subset.scope.str.split(":").str[-1],subset.margin),width="stretch")
                else: st.caption("No orders in this slice.")
            else:
                subset=filtered(hourly,scope,band,week,arm).sort_values("hour_ist")
                if len(subset): st.plotly_chart(margin_bar([f"{int(h):02d}:00" for h in subset.hour_ist],subset.total_margin/subset.orders),width="stretch")
                else: st.caption("No orders in this slice.")
        st.subheader("Demand & service")
        c1,c2=st.columns(2)
        with c1:
            st.caption("Hourly delivered orders · selected week and group")
            h=filtered(hourly,scope,band,week,arm).sort_values("hour_ist")
            if len(h):
                fig=go.Figure(go.Bar(x=h.hour_ist,y=h.orders,marker_color=[TEAL if x<4 else BLUE for x in h.hour_ist],hovertemplate="%{x}:00 · %{y:,} orders<extra></extra>"))
                fig.update_xaxes(dtick=3,tickmode="linear",range=[-.5,23.5])
                st.plotly_chart(styled(fig,ytitle="Orders"),width="stretch")
            else: st.caption("No orders in this slice.")
        with c2:
            st.caption("Eight-week trend · same city/store, band, and group (all weeks)")
            trend=metrics[(metrics.scope==scope)&(metrics.band==band)&(metrics.arm==arm)&(metrics.week!="all")].sort_values("week")
            if len(trend):
                fig=go.Figure(go.Scatter(x=trend.week,y=trend.orders,mode="lines+markers",line=dict(color=TEAL,width=3),hovertemplate="%{x}<br>%{y:,} orders<extra></extra>"))
                st.plotly_chart(styled(fig,ytitle="Orders"),width="stretch")
            else: st.caption("No orders in this slice.")
        if not selected.empty:
            st.subheader("Cost bridge")
            v=r
            fig=go.Figure(go.Waterfall(measure=["absolute","relative","relative","relative","total"],
                x=["Net revenue","Rider","Packaging","Store cost","Contribution"],y=[v.net_revenue,-v.rider_cost,-v.packaging_cost,-v.store_cost,0],
                increasing={"marker":{"color":TEAL}},decreasing={"marker":{"color":RED}},totals={"marker":{"color":BLUE}},
                connector={"line":{"color":MUTED}},textposition="outside"))
            st.plotly_chart(styled(fig,340,"INR"),width="stretch")
            st.caption(f"Net GMV: {inr(v.net_gmv)} · Refund rate: {100*div(v.refund_gmv,v.gmv):.2f}% · Total margin: {inr(v.total_margin)}" if v.gmv else f"Total margin: {inr(v.total_margin)}")
            st.download_button("Download selected aggregate",selected.to_csv(index=False),"zippto_selection.csv","text/csv")
    with testing:
        st.subheader("Experiment: free delivery vs control")
        st.caption("Global randomized experiment · all assigned users · all eight weeks. Sidebar filters do not change this fixed-sample readout.")
        exp=pd.DataFrame(experiment["metrics"])
        weekly=pd.DataFrame(experiment["weekly"])
        freq=exp.loc[exp.metric=="Night orders / assigned user"].iloc[0]
        conv=exp.loc[exp.metric=="Night conversion"].iloc[0]
        mar=exp.loc[exp.metric=="Night variable margin / assigned user"].iloc[0]
        a,b,c=st.columns(3)
        a.metric("Night frequency lift",f"{freq.relative_lift_pct:.2f}%")
        b.metric("Conversion difference",f"{conv.difference*100:+.2f} pp")
        c.metric("Variable margin / user change",inr(mar.difference,2))
        fig=go.Figure(go.Scatter(x=weekly.week,y=weekly.relative_lift_pct,mode="lines+markers",line=dict(color=TEAL,width=3),hovertemplate="%{x}<br>%{y:.2f}% lift<extra></extra>"))
        fig.add_hline(y=0,line_dash="dot",line_color=MUTED)
        st.plotly_chart(styled(fig,340,"Relative frequency lift (%)"),width="stretch")
        st.caption("Lift attenuates from week one to week eight; conversion and daytime frequency effects are not statistically significant.")
        exp=exp[["metric","control","free_delivery","difference","ci_low","ci_high","holm_p_value"]].copy()
        exp["holm_p_value"]=exp.holm_p_value.map(lambda x:"<1e-300" if x==0 else f"{x:.3g}")
        st.dataframe(exp,hide_index=True,width="stretch")
        st.caption("95% confidence intervals at assigned-customer level. Allocated fixed-cost margins are descriptive conditional on shared operating costs.")
    with forecast_tab:
        st.subheader("Four-week night demand forecast")
        fc=json.loads((ASSETS/"forecast.json").read_text())
        st.caption("All cities · 23 Nov–20 Dec 2026 · unchanged operating and pricing policy")
        x,y,z=st.columns(3)
        x.metric("Forecast orders",f"{fc['total_forecast']:,}")
        y.metric("Holdout WAPE",f"{fc['holdout']['wape_pct']:.2f}%")
        z.metric("Holdout daily MAE",f"{fc['holdout']['mae']:.1f}")
        h=pd.DataFrame(fc["history"]); h["date"]=pd.to_datetime(h.date)
        h["week"]=h.date.dt.to_period("W-SUN").dt.start_time
        historical=h.groupby("week").orders.sum().reset_index()
        future=pd.DataFrame(fc["weekly"])
        fig=go.Figure()
        fig.add_trace(go.Scatter(x=historical.week,y=historical.orders,mode="lines+markers",name="Observed",line=dict(color=BLUE,width=3)))
        fig.add_trace(go.Scatter(x=pd.to_datetime(future.week_start),y=future.orders,mode="lines+markers",name="Forecast",line=dict(color=TEAL,width=3,dash="dash"),
            error_y=dict(type="data",symmetric=False,array=future.high80-future.orders,arrayminus=future.orders-future.low80,color=MUTED)))
        st.plotly_chart(styled(fig,360,"Weekly night orders"),width="stretch")
        st.dataframe(future,hide_index=True,width="stretch")
        st.caption("Approximate 80% scenario ranges: five centered weekly backtest residual blocks. Not calibrated coverage guarantees. Only eight weeks of observations; no external covariates.")
        st.link_button("Forecast methodology","https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/forecast.md")
    with chat_tab:
        st.subheader("Ask the data")
        st.caption("Rule-based natural-language analysis over verified aggregates. No LLM, external API, or generated SQL; unsupported questions are declined.")
        fc=json.loads((ASSETS/"forecast.json").read_text())
        quality=json.loads((ASSETS/"data_quality.json").read_text())
        if "messages" not in st.session_state: st.session_state.messages=[]
        st.write("Try: What is the night margin in Hyderabad? | Which city has the highest net GMV? | Compare night and day AOV. | Was free delivery effective?")
        for item in st.session_state.messages:
            with st.chat_message(item["role"]): st.markdown(item["content"])
        prompt=st.chat_input("Ask about Zippto's data",key="zippto_chat")
        if prompt:
            st.session_state.messages.append({"role":"user","content":prompt})
            with st.chat_message("user"): st.markdown(prompt)
            response=answer_data(prompt,metrics,experiment,fc,quality)
            st.session_state.messages.append({"role":"assistant","content":response})
            with st.chat_message("assistant"):st.markdown(response)
    with details:
        st.subheader("Analysis definitions")
        st.markdown("""
- **Night:** 00:00 inclusive to 04:00 exclusive IST.
- **GMV:** gross order value; net GMV subtracts linked refunds.
- **Margin:** 22% × (GMV − discounts) + fees − rider − packaging − overnight store costs.
- **Fixed costs:** ₹2,300 per enabled store per night; spread over its orders. Empty store-nights count in the all-group night margin, not in a customer-specific group or hour.
- **Repeat:** calculated independently for each selection, never added across weeks or stores.
- **Data cleaning:** 340,249 raw rows → 316,981 valid delivered orders; 3,702 duplicates removed, 102,224 UTC rows converted, and 10,005 refund events linked.
- **Privacy:** only aggregate outputs are hosted; no customer or order IDs are included.
""")
        st.link_button("Data quality audit","https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/data_quality.md")
        st.link_button("All 12 SQL answers","https://github.com/roshannair-04/zippto-night-owl/blob/main/reports/answers.md")


if __name__=="__main__":
    main()
