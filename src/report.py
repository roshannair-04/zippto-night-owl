"""Create the public CFO memo and analytical report from validated results."""
import json
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]
INK=colors.HexColor("#152434"); MUTED=colors.HexColor("#546778")
TEAL=colors.HexColor("#077C70"); RED=colors.HexColor("#A93D3B")
PALE=colors.HexColor("#EAF3F3"); RULE=colors.HexColor("#D8E1E7")
W,H=A4; LEFT=42; WIDTH=W-84
REPO="https://github.com/roshannair-04/zippto-night-owl"
LIVE="https://roshannair-04-zippto-night-owl-dashboardapp-r5n5x1.streamlit.app/"


def para(c,text,y,size=10.5,leading=None,color=INK,bold=False,x=LEFT,width=WIDTH):
    style=ParagraphStyle("p",fontName="Helvetica-Bold" if bold else "Helvetica",
        fontSize=size,leading=leading or size*1.35,textColor=color,spaceAfter=0)
    p=Paragraph(text,style)
    _,h=p.wrap(width,H)
    assert y-h>40,(text[:50],y,h)
    p.drawOn(c,x,y-h)
    return y-h


def label(c,text,y):
    return para(c,text,y,12,15,TEAL,True)-7


def page(c,title,subtitle,number,kind="ANALYTICAL REPORT"):
    c.setFillColor(INK);c.rect(0,H-11,W,11,fill=1,stroke=0)
    c.setFillColor(TEAL);c.setFont("Helvetica-Bold",9)
    c.drawString(LEFT,H-43,"ZIPPTO  /  NIGHT OWL  /  "+kind)
    y=para(c,title,H-60,25,30,INK,True)-8
    y=para(c,subtitle,y,10.5,14,MUTED)-18
    c.setStrokeColor(RULE);c.line(LEFT,39,W-LEFT,39)
    c.setFillColor(MUTED);c.setFont("Helvetica",8)
    c.drawString(LEFT,25,"Roshan M Nair  |  Accio AI Open  |  Data Analyst (Gen AI)")
    c.drawRightString(W-LEFT,25,str(number))
    return y


def table(c,headers,rows,y,widths,font=9):
    style=ParagraphStyle("cell",fontName="Helvetica",fontSize=font,leading=font*1.25,textColor=INK)
    hs=ParagraphStyle("head",fontName="Helvetica-Bold",fontSize=font,leading=font*1.25,textColor=colors.white)
    arr=[[Paragraph(escape(str(v)),hs) for v in headers]]+[[Paragraph(escape(str(v)),style) for v in row] for row in rows]
    t=Table(arr,colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),INK),("VALIGN",(0,0),(-1,-1),"TOP"),
                          ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),("TOPPADDING",(0,0),(-1,-1),6),
                          ("BOTTOMPADDING",(0,0),(-1,-1),6),("LINEBELOW",(0,-1),(-1,-1),.5,RULE)]))
    _,h=t.wrap(WIDTH,H)
    assert y-h>40,(headers,y,h)
    t.drawOn(c,LEFT,y-h)
    return y-h-14


def card(c,x,y,w,caption,value,color=INK):
    c.setFillColor(PALE);c.roundRect(x,y-65,w,65,8,fill=1,stroke=0)
    c.setFillColor(MUTED);c.setFont("Helvetica",9);c.drawString(x+12,y-19,caption)
    c.setFillColor(color);c.setFont("Helvetica-Bold",21);c.drawString(x+12,y-46,value)


def money(n):return f"{n:,.2f}"
def num(n):return f"{n:,}"
def metric(exp,name):return next(v for v in exp["metrics"] if v["metric"]==name)
def markdown_link(text,url):return f'<link href="{url}" color="#077C70">{escape(text)}</link>'


def load_values():
    a=json.loads((ROOT/"data/processed/answers.json").read_text())
    q=json.loads((ROOT/"data/processed/data_quality.json").read_text())
    e=json.loads((ROOT/"dashboard/assets/experiment.json").read_text())
    df=pd.read_csv(ROOT/"dashboard/assets/dashboard_metrics.csv")
    base=df[(df.scope=="all")&(df.week=="all")&(df.arm=="all")]
    return a,q,e,df,base


def memo(a,q,e,df,base):
    c=canvas.Canvas(str(ROOT/"reports/cfo_memo.pdf"),pagesize=A4)
    c.setTitle("Zippto Night Owl | CFO decision memo")
    night=base[base.band=="night"].iloc[0]; day=base[base.band=="day"].iloc[0]
    y=page(c,"CFO decision memo","To: CFO and Growth leadership  |  Review window: 28 Sep - 22 Nov 2026 IST",1,"DECISION MEMO")
    y=label(c,"Decision",y)
    y=para(c,"<b>Do not expand overnight delivery or continue a blanket free-delivery waiver.</b> Keep a tightly controlled pilot in Bengaluru and Mumbai, where losses are smaller. Test shorter operating windows or fewer enabled stores in Hyderabad and Gurugram rather than immediately shutting every night operation.",y,12,16)-17
    y=label(c,"Three pieces of evidence",y)
    for title,body,color in [
        ("1. Overnight losses are structural in the supplied cost model.",f"Night orders lose INR {abs(night.total_margin/night.orders):.2f} each (INR {abs(night.total_margin)/1e5:.2f} lakh total); daytime earns INR {day.total_margin/day.orders:.2f}/order. Shared overnight store costs total INR {night.store_cost/1e5:.2f} lakh. All four overnight cities are negative.",RED),
        ("2. The free-delivery waiver destroys incremental margin.","Random assignment increased night order frequency by 14.85%, but reduced night variable margin per assigned user by INR 12.48 (95% CI: -14.16 to -10.80). Conversion changed by only 0.35 percentage points, not statistically significant.",RED),
        ("3. Early lift is not durable evidence of habit.","Frequency lift fell from 36.57% in week one to -0.03% in week eight. The early-to-late decline is significant; daytime frequency shows no significant randomized spillover. High repeat among night adopters (85.72%) is descriptive, not retention causality.",TEAL)
    ]:
        y=para(c,title,y,11.2,14,color,True)-3
        y=para(c,body,y,10.5,14)-12
    y=label(c,"Next decision and guardrails",y)
    y=para(c,"Run a four-week, pre-specified pilot comparing fee/threshold policies and lower-cost night footprints. Track variable margin per assigned user, fully allocated contribution per store-night, conversion, on-time delivery and refunds. Expand only once contribution is non-negative with operational quality protected; avoid treating early demand lift as a success metric on its own.",y,10.5,14)-12
    y=label(c,"Risks and limits",y)
    y=para(c,"Eight weeks cannot establish long-term habit. There is no randomized no-night-launch arm, and shared store capacity may create interference. Cost-sheet contribution excludes corporate overhead and uses stated refund treatment; refund-adjusted night margin is worse (INR -24.36/order). Closing stores may have costs not supplied.",y,10.2,13.6)-12
    y=para(c,"Evidence: "+markdown_link("Public repository and reproducible analysis",REPO),y,9.2,12,MUTED)
    c.showPage();c.save()


def answer_text(r):
    return " | ".join("; ".join(str(k).replace("_"," ")+": "+str(v) for k,v in row.items() if v is not None) for row in r["answers"])


def query(c,sql,y):
    lines=[]
    for l in sql.splitlines():
        lines.extend(textwrap.wrap(l,width=88,subsequent_indent="    ",replace_whitespace=False,break_long_words=False,break_on_hyphens=False) or [""])
    height=14+len(lines)*11
    assert y-height>42,(sql[:40],y,height)
    c.setFillColor(PALE);c.roundRect(LEFT,y-height,WIDTH,height,4,fill=1,stroke=0)
    c.setFont("Courier",9);c.setFillColor(INK)
    for i,l in enumerate(lines): c.drawString(LEFT+7,y-12-i*11,l)
    return y-height-12


def final_report(a,q,e,df,base):
    c=canvas.Canvas(str(ROOT/"reports/final_report.pdf"),pagesize=A4)
    c.setTitle("Zippto Night Owl | Analytical report")
    night=base[base.band=="night"].iloc[0];day=base[base.band=="day"].iloc[0]
    y=page(c,"Are nights earning their keep?","Decision-focused analysis of the first eight launch weeks and preceding eight-week baseline.",1)
    cw=(WIDTH-20)/3
    card(c,LEFT,y,cw,"Night margin / order","INR -21.52",RED)
    card(c,LEFT+cw+10,y,cw,"Day margin / order","INR 97.17",TEAL)
    card(c,LEFT+2*(cw+10),y,cw,"Night loss","INR 6.32L",RED)
    y-=83
    y=label(c,"Executive finding",y)
    y=para(c,"The CFO's profitability concern is supported by the supplied cost model. Free delivery increases overnight order frequency but worsens variable margin per assigned customer; the frequency effect largely disappears by week eight. Recommend pausing expansion and blanket waivers, then testing a smaller, priced operational footprint.",y,11,15)-15
    y=label(c,"Data and reproducibility",y)
    y=table(c,["Diagnostic","Raw / affected","After or treatment"],[
        ("Records",num(q["raw_rows"]),num(q["clean_delivered_rows"])+" valid delivered"),
        ("Exact duplicates",num(q["exact_duplicates"]),"Removed"),
        ("Additional duplicates",num(q["normalized_additional_duplicates"]),"Removed after normalization"),
        ("City aliases",num(q["raw_city_alias_rows"]),"Canonical four cities"),
        ("UTC records",num(q["raw_utc_rows"]),"Explicit UTC + 05:30"),
        ("Test events",num(q["raw_test_rows"]),num(q["unique_test_rows"])+" unique excluded"),
        ("Non-test cancellations",num(q["unique_cancelled_non_test"]),"Excluded"),
        ("Refund events",num(q["raw_refund_rows"]),num(q["unique_refund_rows"])+" unique linked"),
        ("Missing delivery duration",num(q["raw_missing_delivered_minutes"]),"0 delivered missing"),
    ],y,[176,120,WIDTH-296])
    y=para(c,"17,710 UTC rows change their night/day label after timezone correction. Refunds attach to original order IDs (strip terminal -R); 36 late refunds are included. Night is [00:00, 04:00) IST and launch is 28 Sep 00:00 IST.",y,10,13.5)-9
    y=para(c,"Full audit: "+markdown_link("reports/data_quality.md",REPO+"/blob/main/reports/data_quality.md")+"  |  "+markdown_link("Cleaning SQL",REPO+"/blob/main/sql/data_quality.sql"),y,9,12,MUTED)
    c.showPage()

    y=page(c,"Unit economics","Primary cost-sheet definition; amounts are INR. Contribution is not company-wide profit.",2)
    y=para(c,"<b>Net revenue</b> = 22% x (GMV - discount) + delivery fee.<br/><b>Contribution</b> = net revenue - rider - packaging - allocated store operating costs.",y,11,15)-15
    items=[("GMV","gmv"),("Net revenue","net_revenue"),("Rider cost","rider_cost"),("Packaging","packaging_cost"),("Night store cost","store_cost"),("Contribution","total_margin")]
    y=table(c,["Cost build-up","Day","Night"],[(name,money(day[col]),money(night[col])) for name,col in items]+[
        ("Orders",num(int(day.orders)),num(int(night.orders))),
        ("Margin / order",money(day.total_margin/day.orders),money(night.total_margin/night.orders))],y,[200,155,WIDTH-355])
    y=label(c,"Night margin by city (INR per order)",y)
    rows=df[(df.scope.str.startswith("city:"))&(df.band=="night")&(df.week=="all")&(df.arm=="all")].copy()
    rows["margin"]=rows.total_margin/rows.orders
    for _,row in rows.sort_values("margin",ascending=False).iterrows():
        v=row.margin;name=row.scope.split(":")[-1]
        c.setFillColor(INK);c.setFont("Helvetica",10); c.drawString(LEFT,y-12,name)
        c.setFillColor(PALE);c.roundRect(LEFT+100,y-15,WIDTH-180,13,3,fill=1,stroke=0)
        c.setFillColor(RED);c.roundRect(LEFT+100,y-15,max(2,(WIDTH-180)*abs(v)/55),13,3,fill=1,stroke=0)
        c.setFont("Helvetica-Bold",10);c.drawRightString(W-LEFT,y-12,money(v))
        y-=27
    y-=12
    y=para(c,"16 enabled stores x 56 nights x INR 2,300 = INR 2,060,800. All 896 store-nights have orders in this extract; zero-order nights are nevertheless represented in the calendar/cost ledger and tested. Under a refund-margin sensitivity, night margin is INR -24.36/order versus -21.52 primary.",y,10,14)-10
    y=para(c,"Source: "+markdown_link("unit economics SQL and detailed city breakdown",REPO+"/blob/main/reports/unit_economics.md"),y,9,12,MUTED)
    c.showPage()

    y=page(c,"Experiment: lift is not profit","Randomized free-delivery eligibility; customer-level intention-to-treat analysis (42,000 users).",3)
    y=para(c,"Assignment: 20,902 control vs 21,098 free delivery. Sample-ratio mismatch p=0.339; city balance p=0.492. Pre-period order and GMV differences are small; tenure differs by 2.95 days (SMD -0.0255). All observed night fees comply.",y,10.5,14)-13
    rows=[]
    for name,short in [("Night conversion","Conversion (%; CI pp)"),("Night orders / assigned user","Orders / assigned user"),("Night AOV","AOV (INR)"),("Night variable margin / assigned user","Variable margin/user (INR)"),("Night allocated margin / order","Allocated margin/order (INR)"),("Day orders / assigned user","Day orders/user")]:
        m=metric(e,name); factor=100 if name=="Night conversion" else 1
        fmt=lambda v:f"{v*factor:.3f}" if factor==1 else f"{v*factor:.2f}%"
        rows.append((short,fmt(m["control"]),fmt(m["free_delivery"]),f"[{m['ci_low']*factor:.3f}, {m['ci_high']*factor:.3f}]",f"{m['holm_p_value']:.2g}"))
    y=table(c,["Metric","Control","Free","95% CI diff.","Holm p"],rows,y,[177,72,72,117,WIDTH-438],8.5)
    y=label(c,"Novelty: weekly relative lift",y)
    plot_y=y-145; plot_x=LEFT+26; plot_w=WIDTH-49; plot_h=127
    for v in [0,10,20,30,40]:
        yy=plot_y+v/40*plot_h;c.setStrokeColor(RULE);c.line(plot_x,yy,plot_x+plot_w,yy)
        c.setFillColor(MUTED);c.setFont("Helvetica",8);c.drawRightString(plot_x-5,yy-3,f"{v}%")
    pts=[]
    for i,row in enumerate(e["weekly"]):
        x=plot_x+i*plot_w/7; yy=plot_y+row["relative_lift_pct"]/40*plot_h;pts.append((x,yy))
        c.setFillColor(MUTED);c.setFont("Helvetica",8);c.drawCentredString(x,plot_y-16,f"W{i+1}")
    c.setStrokeColor(TEAL);c.setLineWidth(2)
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]):c.line(x0,y0,x1,y1)
    for x,yy in pts:c.setFillColor(TEAL);c.circle(x,yy,3.2,stroke=0,fill=1)
    y=plot_y-29
    y=para(c,"Lift decreases from 36.57% (W1) to -0.03% (W8). First-two vs last-two week difference in changes: -0.0222 weekly orders/user (95% CI -0.0279 to -0.0165; p=2.35e-14). All assigned users remain in each week's denominator.",y,10,13.5)-9
    y=para(c,"Welch intervals on customer-level outcomes; ratio outcomes use user-level delta-method influence scores. Allocated fixed-cost differences are descriptive because the arms share store costs. No sessions or no-night-launch arm are available.",y,10,13.5)-9
    y=para(c,"Full statistical readout: "+markdown_link("reports/experiment.md",REPO+"/blob/main/reports/experiment.md"),y,9,12,MUTED)
    c.showPage()

    y=page(c,"Decision, dashboard and AI judgment","Evidence-based recommendation and transparent limitations.",4)
    y=label(c,"Recommended operating policy",y)
    y=para(c,"Pause expansion and blanket free delivery. Test fee thresholds and lower-cost overnight capacity, prioritizing Bengaluru and Mumbai for a controlled pilot; examine reduced hours or fewer enabled stores in Hyderabad/Gurugram. Set a non-negative contribution target and monitor service/refund guardrails. Do not infer that night service itself causes habit formation from a fee-only experiment.",y,11,15)-16
    y=label(c,"Bonus: daytime ordering",y)
    y=table(c,["Cohort","Users","Baseline day/user","Launch day/user"],[
        (x["cohort"],num(x["customers"]),f"{x['pre_day_orders']:.4f}",f"{x['post_day_orders']:.4f}") for x in e["daytime_cohorts"]
    ],y,[164,85,131,WIDTH-380])
    y=para(c,"Adoption cohorts are post-treatment and descriptive. The causal randomized daytime frequency difference is +0.0326 orders/user (95% CI -0.0260 to +0.0912); not significant.",y,10,14)-14
    y=label(c,"Bonus: demand forecast",y)
    fc=json.loads((ROOT/"dashboard/assets/forecast.json").read_text())
    y=para(c,f"Four-week night-demand forecast: {fc['total_forecast']:,} orders (23 Nov - 20 Dec), with an approximate 80% scenario range of {fc['scenario_total_low80']:,} to {fc['scenario_total_high80']:,}. Recent 14-day mean selected by chronological validation; separate final holdout WAPE {fc['holdout']['wape_pct']:.2f}%. Conditional on unchanged policy; eight weeks is limited. "+markdown_link("Methodology",REPO+"/blob/main/reports/forecast.md"),y,10,14)-14
    y=label(c,"Dashboard",y)
    y=para(c,"Streamlit dashboard uses exact-filter aggregates for city, store, hour band, week and experiment group: orders, GMV, AOV, margin/order, repeat and on-time. It also includes cost bridge, hourly demand, weekly trend and a fixed-sample experiment tab. The forecast and constrained natural-language data assistant are included. Source and local launch command: "+markdown_link("dashboard README",REPO)+". Public app: "+markdown_link("Open live Streamlit dashboard",LIVE)+". Verified public access and hosted chat.",y,10,14)-15
    y=label(c,"AI judgment and independent verification",y)
    y=para(c,"AI helped profile CSV files, implement SQL and tests, build the UI and draft reports. The initial DuckDB relation smoke test incorrectly used fetchone(); the installed version rejected it. We replaced it with fetchall() and independently matched the 340,249-row count. Initial exact duplicate profiling (1,133) was insufficient for the business question; canonical normalization exposed 2,569 more, and an independent CSV/datetime implementation reconciled 3,702 removals. Statistical output initially printed an underflowed p-value as zero; corrected to a bound. Tests also verify cost reconciliation, empty nights, experimental denominator, ratios and dashboard filters.",y,10,14)-12
    y=para(c,"Risk: only eight launch weeks, possible shared-capacity interference, and a specified simplified cost model. All raw data is excluded from Git; report and public dashboard contain aggregate results.",y,10,14)-10
    y=para(c,"Verification notes: "+markdown_link("docs/AI_USAGE.md",REPO+"/blob/main/docs/AI_USAGE.md"),y,9,12,MUTED)
    c.showPage()

    for page_no,group in enumerate([a[:4],a[4:8],a[8:]],5):
        y=page(c,"Business question answer table",f"SQL appendix | Q{group[0]['question']} - Q{group[-1]['question']} | all queries run against the cleaned analytical views.",page_no)
        for item in group:
            y=para(c,f"Q{item['question']}  {escape(item['title'])}",y,11,14,TEAL,True)-5
            y=para(c,escape(answer_text(item)),y,9.2,12,INK)-7
            y=query(c,item["query"],y)
        c.showPage()
    c.save()


if __name__=="__main__":
    values=load_values()
    memo(*values);final_report(*values)
    print("Created CFO memo and final report PDFs.")
