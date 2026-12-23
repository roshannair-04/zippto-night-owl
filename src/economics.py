"""Calculate cost components and answer all twelve questions from the source data."""
import json
import re
from pathlib import Path
import duckdb
from src.cleaning import ROOT, RAW, OUT, load, validate


def build_economics(conn, raw_dir=RAW):
    params = json.loads((raw_dir / "cost_sheet.json").read_text())
    conn.execute("""CREATE OR REPLACE TABLE cost_parameters AS SELECT
        ?::DECIMAL(9,4) AS goods_margin, ?::DECIMAL(18,2) AS packaging_cost,
        ?::DECIMAL(18,2) AS night_store_cost""",
        [params["gross_margin_on_goods"], params["packaging_cost_per_order"], params["night_store_cost_per_store_per_night_inr"]])
    conn.execute("CREATE OR REPLACE TABLE rider_hour_cost AS SELECT hour::INTEGER AS hour, rider_cost_per_order::DECIMAL(18,2) AS rider_cost_per_order FROM read_csv_auto(?)",
                 [str(raw_dir / "cost_rider_by_hour.csv")])
    conn.execute((ROOT / "sql/unit_economics.sql").read_text())


def check_economics(conn):
    assert conn.execute("SELECT count(*)=24 AND count(DISTINCT hour)=24 AND min(hour)=0 AND max(hour)=23 FROM rider_hour_cost").fetchone()[0]
    assert conn.execute("SELECT count(*) FROM order_economics WHERE rider_cost IS NULL OR contribution_margin IS NULL").fetchone()[0] == 0
    assert conn.execute("SELECT count(*)=56*(SELECT count(*) FROM stores WHERE night_enabled) FROM store_nights").fetchone()[0]
    fixed, allocated = conn.execute("SELECT (SELECT sum(night_store_cost) FROM store_nights),(SELECT sum(store_cost) FROM margin_ledger)").fetchone()
    assert abs(float(fixed)-allocated) < .0001, (fixed, allocated)
    ledger_n, clean_n = conn.execute("SELECT (SELECT sum(orders) FROM margin_ledger),(SELECT count(*) FROM delivered_orders WHERE since_launch)").fetchone()
    assert ledger_n == clean_n
    mismatch = conn.execute("""SELECT abs(sum(net_revenue-rider_cost-packaging_cost-store_cost)-sum(contribution_margin))
        FROM margin_ledger""").fetchone()[0]
    assert mismatch < .0001


def questions(conn):
    raw = (ROOT / "sql/business_questions.sql").read_text()
    sections = re.split(r"(?m)^-- Q(\d{2}): (.+)\n", raw)
    results = []
    for i in range(1, len(sections), 3):
        number, title, query = sections[i:i+3]
        rel = conn.execute(query.strip())
        cols = [column[0] for column in rel.description]
        results.append({"question": number, "title": title, "query": query.strip(),
                        "answers": [dict(zip(cols, row)) for row in rel.fetchall()]})
    assert len(results) == 12
    return results


def write_answer_table(results):
    # Aggregate outputs only; no individual customer/order rows.
    lines = ["# The 12 business questions", "", "Generated from the official dataset by `python -m src.economics`.",
             "Costs use the supplied formula, including all store-nights. Currency is INR; percentages are percentage units.", "",
             "| Q | Answer | SQL query |", "|---|---|---|"]
    for result in results:
        answer = "<br>".join("; ".join(f"{k}: {v}" for k,v in row.items() if v is not None) for row in result["answers"])
        query = " ".join(result["query"].split()).replace("|", "&#124;")
        lines.append(f'| {result["question"]}. {result["title"]} | {answer} | `{query}` |')
    (ROOT / "reports/answers.md").write_text("\n".join(lines)+"\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as conn:
        load(conn)
        validate(conn)
        build_economics(conn)
        check_economics(conn)
        results = questions(conn)
        (OUT / "answers.json").write_text(json.dumps(results, indent=2, default=str)+"\n")
        write_answer_table(results)
        for table in ("order_economics", "store_nights", "margin_ledger", "margin_by_city_band"):
            conn.execute(f"COPY (SELECT * FROM {table}) TO ? (FORMAT PARQUET)", [str(OUT / f"{table}.parquet")])
        print(json.dumps([{"question":r["question"],"answers":r["answers"]} for r in results], indent=2, default=str))
        print("Store-nights, empty store-nights, total cost:", conn.execute("SELECT count(*),count(*) FILTER (WHERE night_orders=0),sum(night_store_cost) FROM store_nights").fetchone())
        print("City and band margins:", conn.execute("SELECT city,hour_band,round(margin_per_order,2),round(refund_adjusted_margin_per_order,2) FROM margin_by_city_band ORDER BY city,hour_band").fetchall())


if __name__ == "__main__":
    main()
