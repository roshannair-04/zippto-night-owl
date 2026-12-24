# Zippto Night Owl

**[Live public dashboard](https://roshannair-04-zippto-night-owl-dashboardapp-r5n5x1.streamlit.app/)** | [Final report](reports/final_report.pdf) | [CFO memo](reports/cfo_memo.pdf)

An analytical investigation of the profitability and customer behavior of midnight-to-4 AM grocery delivery for the Accio AI Open Data Analyst (Gen AI) Build round.

## Status

All mandatory requirements and three bonus analyses implemented; public dashboard deployed and verified.

## Reproduce locally

1. Install Python 3.11 and uv.
2. Extract the official challenge dataset into `data/raw/`.
3. Run `uv sync` to install dependencies.

All timestamps will be interpreted in IST. The raw dataset is excluded from version control; obtain it from the competition portal.

## Project structure

- `src/`: data transformations and analytical pipelines
- `sql/`: reproducible SQL answers
- `dashboard/`: Streamlit dashboard
- `reports/`: CFO memo and final report
- `tests/`: automated validation
- `docs/`: methodology and AI usage

## License

Project code is MIT licensed. This does not grant rights to the supplied challenge dataset.

## M1 — Data quality

Run `uv run python -m src.cleaning` and `uv run python -m pytest -q`.
The pipeline uses explicit timezone conversion, canonical city mapping, event
deduplication, test/cancelled exclusion and refund reconciliation. See
[the data quality audit](reports/data_quality.md) for counts and decisions.

## M2 and M3 — Unit economics and business questions

Run `uv run python -m src.economics` to generate local economic tables and the
[12-question answer table](reports/answers.md). See the
[unit economics report](reports/unit_economics.md) for the component breakdown,
fixed store-night reconciliation and refund sensitivity.

## M4 — Experiment readout

Run `uv run python -m src.experiment`. See the [experiment report](reports/experiment.md)
for randomisation checks, customer-level intention-to-treat outcomes, ratio-aware
confidence intervals, multiplicity adjustments, and the weekly novelty effect.

## M5 — Dashboard

Local: `uv run streamlit run dashboard/app.py`.

The dashboard ships only precomputed aggregate assets (no customer or order
records). Reproduce those assets from the official dataset using
`uv run python -m src.dashboard_data`. Filters cover city, store drill-down,
hour band, launch week and experiment assignment. Repeat rates are computed at
the precise filter grain rather than summing distinct customers. The experiment
tab is a fixed global randomized readout, independent of the sidebar filters.

Live deployment: https://roshannair-04-zippto-night-owl-dashboardapp-r5n5x1.streamlit.app/ (public, verified). To redeploy on Streamlit Community Cloud, select this public repository, branch
`main`, entrypoint `dashboard/app.py`, Python 3.11, and deploy. The root
`requirements.txt` contains only dashboard runtime dependencies.

## Submission documents

- [One-page CFO decision memo](reports/cfo_memo.pdf)
- [Final analytical report and SQL appendix](reports/final_report.pdf)
- [AI judgment and verification log](docs/AI_USAGE.md)

Generate PDFs after running the cleaning, economics and dashboard-data pipeline:
`uv run python -m src.report`. ReportLab is a development dependency only.

## Bonus analyses

- Daytime ordering behavior: [experiment report](reports/experiment.md).
- Four-week demand forecast: `uv run python -m src.forecast`; [chronological validation and forecast](reports/forecast.md).
- Ask-the-data chat: the Streamlit tab maps natural-language questions to verified
  aggregate metrics or predefined analysis summaries. It is rule-based, not a
  generative model; it declines unsupported requests and never runs arbitrary SQL.

Regenerate public dashboard assets with `uv run python -m src.dashboard_data`
and `uv run python -m src.forecast`; both require the locally supplied data.
