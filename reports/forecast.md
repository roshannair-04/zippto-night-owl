# Bonus — four-week night demand forecast

Target: delivered night orders across all cities, 23 Nov–20 Dec 2026 IST. Conditional on the observed operating footprint and fee experiment mix remaining stable. Not a forecast under the recommended new pricing policy.

56 daily observations; three chronological seven-day validation folds within days 1–42; final 14-day holdout used only for evaluation before refitting on all history.

| Model | Rolling MAE | RMSE | WAPE |
|---|---:|---:|---:|
| recent_14_day_mean | 23.33 | 29.35 | 4.56% |
| weekday_mean_last_4_weeks | 28.54 | 34.30 | 5.58% |
| seasonal_naive | 24.38 | 30.50 | 4.77% |

Selected by validation MAE: **recent_14_day_mean**. Untouched 14-day holdout MAE 14.50, RMSE 22.13, WAPE 2.86%.

| Week starting | Point forecast | Approx. 80% scenario range |
|---|---:|---:|
| 2026-11-23 | 3,552 | 3,402–3,708 |
| 2026-11-30 | 3,552 | 3,402–3,708 |
| 2026-12-07 | 3,552 | 3,402–3,708 |
| 2026-12-14 | 3,552 | 3,402–3,708 |

Four-week total: **14,210** orders; empirical scenario range 13,937–14,478.

Range construction: seeded resampling of five centered seven-day residual blocks from chronological forecasts; 10th–90th percentiles, expanded if necessary to contain the point forecast. Weekly and total point forecasts are rounded independently. Only eight weeks of launch data, so the interval is an illustrative scenario range, not guaranteed calibrated coverage. No holiday, weather, advertising or policy covariates are available. Do not interpret this as a causal forecast after operational changes.

Reproduce: `uv run python -m src.forecast`.
