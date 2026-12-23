# Zippto Night Owl

An analytical investigation of the profitability and customer behavior of midnight-to-4 AM grocery delivery for the Accio AI Open Data Analyst (Gen AI) Build round.

## Status

Project setup. Analytical results are not yet validated.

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
