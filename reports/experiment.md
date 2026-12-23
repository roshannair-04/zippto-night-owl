# M4 — Free-delivery experiment

Randomized unit: customer; treatment is assignment to free overnight delivery. Window: 28 Sep–22 Nov 2026 IST. All assigned users included (intention to treat). Conversion means at least one delivered night order; no sessions or app visits are supplied.

## Randomisation and integrity

- Control: 20,902; free delivery: 21,098. 50:50 sample ratio mismatch test: p=0.339.
- City distribution chi-square test: p=0.492.

| Baseline metric | Control | Free delivery | Standardized difference | p |
|---|---:|---:|---:|---:|
| tenure_days | 256.5688 | 253.6172 | -0.0255 | 0.00885 |
| pre_orders | 3.4141 | 3.4076 | -0.0021 | 0.826 |
| pre_gmv | 1972.9106 | 1961.7794 | -0.0061 | 0.534 |
| city: Bengaluru | 0.3406 | 0.3439 | 0.0069 | 0.478 |
| city: Gurugram | 0.1817 | 0.1767 | -0.0129 | 0.185 |
| city: Hyderabad | 0.1785 | 0.1767 | -0.0048 | 0.62 |
| city: Mumbai | 0.2992 | 0.3027 | 0.0077 | 0.431 |

Balance checks are diagnostics, not proof of randomization. Standardized differences describe magnitude; p-values are unadjusted. Tenure differs by about 3 days and is statistically significant, but the standardized difference is small (about 0.026 SD). Baseline order frequency and GMV show no meaningful imbalance.

| Group | Night orders | Min/max fee | Violations |
|---|---:|---:|---:|
| control | 13,589 | ₹25.00 / ₹25.00 | 0 |
| free_delivery | 15,754 | ₹0.00 / ₹0.00 | 0 |

## Outcomes

Difference = free delivery − control. Conversion is a fraction (multiply by 100 for percentage points). Monetary values are INR. 95% intervals and two-sided Welch tests are calculated at the assigned customer level; order-level ratios use user-cluster delta-method influence values, not independent orders. Holm-adjusted p-values account for the nine reported outcomes. CIs are individual, not simultaneous.

| Metric | Control | Free delivery | Difference | 95% CI | p | Holm p |
|---|---:|---:|---:|---|---:|---:|
| Night conversion | 0.2118 | 0.2153 | 0.0035 | [-0.0043, 0.0114] | 0.377 | 0.826 |
| Night orders / assigned user | 0.6501 | 0.7467 | 0.0966 | [0.0670, 0.1262] | 1.66e-10 | 8.3e-10 |
| Night variable margin / assigned user | 40.2984 | 27.8211 | -12.4774 | [-14.1554, -10.7993] | 5.5e-48 | 3.3e-47 |
| Night allocated margin / assigned user | -5.4058 | -24.5768 | -19.1711 | [-20.5000, -17.8421] | 4.88e-174 | 3.42e-173 |
| Day orders / assigned user | 3.4213 | 3.4539 | 0.0326 | [-0.0260, 0.0912] | 0.275 | 0.826 |
| All-hours variable margin / assigned user | 371.8357 | 364.3706 | -7.4650 | [-13.7721, -1.1580] | 0.0204 | 0.0814 |
| Night AOV | 474.5427 | 475.5359 | 0.9932 | [-4.2066, 6.1930] | 0.708 | 0.826 |
| Night variable margin / order | 61.9853 | 37.2584 | -24.7269 | [-25.8681, -23.5857] | &lt;1e-300 | &lt;1e-300 |
| Night allocated margin / order | -8.3149 | -32.9137 | -24.5987 | [-26.1694, -23.0281] | 1.18e-204 | 9.4e-204 |

Night frequency relative lift: **14.85%**.

Variable margin excludes fixed overnight store cost; it is the more direct incremental metric if operating hours remain unchanged. Allocated margin includes the observed per-store-night order share of the common fixed cost. Group allocation depends on both arms' demand, so treat allocated-margin CIs as descriptive conditional on observed allocations, not independent causal fixed-cost estimates. There are zero empty store-nights in this extract; an empty store-night has no attributable customer and remains a common fixed cost, not an arm-specific outcome. AOV and per-order margin are order-weighted ratios conditional on realized demand; treatment changes who orders, so they are not pure same-user causal effects. The user-level variable margin includes zero-order customers and preserves the randomized denominator.

## Novelty effect

| Week start | Control orders/user | Free orders/user | Difference | 95% CI | Relative lift | Holm p (8 weeks) |
|---|---:|---:|---:|---|---:|---:|
| 2026-09-28 | 0.0794 | 0.1084 | 0.0290 | [0.0222, 0.0358] | 36.57% | 4.49e-16 |
| 2026-10-05 | 0.0789 | 0.1003 | 0.0214 | [0.0149, 0.0280] | 27.19% | 9.15e-10 |
| 2026-10-12 | 0.0851 | 0.0954 | 0.0103 | [0.0037, 0.0169] | 12.05% | 0.00933 |
| 2026-10-19 | 0.0790 | 0.0904 | 0.0114 | [0.0051, 0.0177] | 14.42% | 0.00227 |
| 2026-10-26 | 0.0801 | 0.0883 | 0.0082 | [0.0019, 0.0145] | 10.19% | 0.0337 |
| 2026-11-02 | 0.0815 | 0.0917 | 0.0102 | [0.0038, 0.0166] | 12.51% | 0.00873 |
| 2026-11-09 | 0.0819 | 0.0880 | 0.0061 | [-0.0003, 0.0125] | 7.47% | 0.124 |
| 2026-11-16 | 0.0843 | 0.0842 | -0.0000 | [-0.0063, 0.0063] | -0.03% | 0.994 |

Exploratory first-two vs last-two week comparison: free minus control change in weekly orders/user = -0.0222, 95% CI [-0.0279, -0.0165], p=2.35e-14. This uses paired within-user changes and tests whether the lift attenuates, rather than testing separate significance by week. It does not prove a long-term habit.

## Bonus — Daytime behavior

| Observational cohort | Users | Pre-launch day orders/user | Post-launch day orders/user | Change |
|---|---:|---:|---:|---:|
| night adopters | 8,968 | 3.4539 | 3.4391 | -0.0148 |
| non-adopters | 33,032 | 3.3991 | 3.4373 | 0.0382 |

Night adoption is a post-treatment behavior: these cohort comparisons are descriptive and subject to selection bias. The randomized daytime orders/user contrast above instead estimates the effect of eligibility for free night delivery on daytime frequency.

## Interpretation

Free delivery raises night orders per assigned user, but the test does not establish a conversion increase or an AOV change. The variable margin per assigned user falls significantly: extra demand does not compensate for foregone delivery fees. The all-hours variable-margin difference is not significant after Holm correction. The week-one lift attenuates toward zero by week eight; do not extrapolate early lift as durable growth. The randomized daytime effect is not significant; the descriptive adopter/non-adopter comparison also does not establish daytime spillover.

## Risks

- Eight weeks is short; novelty, holidays and seasonality may limit generalizability.
- Delivery completion is the available outcome, not visit-to-order conversion or independently observed customer habit.
- Shared stores and riders mean interference between users is possible; standard errors assume independent customers. No separate no-night-launch randomized arm exists.
- This is the effect of free-delivery eligibility, not the effect of launching night operations. No claim of incremental long-term retention or causal adoption difference is warranted.
- Refund-adjusted accounting and capacity changes could affect economics. The primary analysis uses the supplied cost sheet.

Reproduce with `python -m src.experiment`; see `sql/experiment.sql` and `src/experiment.py`.
