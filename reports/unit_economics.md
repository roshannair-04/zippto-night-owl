# M2 — Unit economics (28 September–22 November 2026 IST)

All amounts INR. M3 answer SQL uses the cost-sheet definition literally:

- **Net revenue** = 22% × (gross GMV − discounts) + delivery fees.
- **Contribution margin** = net revenue − rider cost (hour-specific) − packaging − allocated overnight store cost.
- **Margin per order** = total contribution margin / delivered orders; do not average city margins without weighting.
- Net GMV and refund rates use linked refund magnitudes separately. As a sensitivity scenario, subtract 22% of refunded GMV from primary contribution margin, assuming reversals of goods margin but no reversal of delivery fees or fulfillment costs. Actual refund accounting is not supplied, so this is a scenario, not a replacement of the cost-sheet answer.

## Night and day

| Band | Orders | GMV | Discounts | Delivery fees | Net revenue | Rider | Packaging | Store cost | Total margin | Margin/order | Refund-adjusted margin/order |
|---|---|---|---|---|---|---|---|---|---|---|---|
| day | 144,383 | 83,063,651.18 | 1,693,106.82 | 2,165,745.00 | 20,067,264.76 | 5,026,270.00 | 1,010,681.00 | 0.00 | 14,030,313.76 | 97.17 | 94.88 |
| night | 29,343 | 13,940,154.26 | 318,078.94 | 339,725.00 | 3,336,581.57 | 1,701,894.00 | 205,401.00 | 2,060,800.00 | -631,513.43 | -21.52 | -24.36 |

## City × hour band

| City | Band | Orders | GMV | Discounts | Delivery fees | Net revenue | Rider | Packaging | Store cost | Total margin | Margin/order | Refund-adjusted margin/order |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bengaluru | day | 48,679 | 27,962,302.45 | 569,550.80 | 730,185.00 | 6,756,590.36 | 1,694,742.00 | 340,753.00 | 0.00 | 4,721,095.36 | 96.98 | 94.67 |
| Bengaluru | night | 10,070 | 4,806,626.25 | 108,174.99 | 118,275.00 | 1,151,934.28 | 584,060.00 | 70,490.00 | 515,200.00 | -17,815.72 | -1.77 | -4.69 |
| Gurugram | day | 25,770 | 14,882,048.36 | 306,093.25 | 386,550.00 | 3,593,260.12 | 897,068.00 | 180,390.00 | 0.00 | 2,515,802.12 | 97.63 | 95.35 |
| Gurugram | night | 5,239 | 2,469,618.56 | 57,209.25 | 59,625.00 | 590,355.05 | 303,862.00 | 36,673.00 | 515,200.00 | -265,379.95 | -50.65 | -53.49 |
| Hyderabad | day | 25,581 | 14,712,791.02 | 301,868.26 | 383,715.00 | 3,554,118.01 | 890,202.00 | 179,067.00 | 0.00 | 2,484,849.01 | 97.14 | 94.91 |
| Hyderabad | night | 5,061 | 2,420,228.80 | 56,052.32 | 60,150.00 | 580,268.83 | 293,538.00 | 35,427.00 | 515,200.00 | -263,896.17 | -52.14 | -54.67 |
| Mumbai | day | 44,353 | 25,506,509.35 | 515,594.51 | 665,295.00 | 6,163,296.26 | 1,544,258.00 | 310,471.00 | 0.00 | 4,308,567.26 | 97.14 | 94.83 |
| Mumbai | night | 8,973 | 4,243,680.65 | 96,642.38 | 101,675.00 | 1,014,023.42 | 520,434.00 | 62,811.00 | 515,200.00 | -84,421.58 | -9.41 | -12.34 |

## Store-night reconciliation

There are 16 enabled stores and 56 launch nights: 896 store-nights at ₹2,300 each = ₹2,060,800 fixed overnight cost. All 896 happen to have delivered orders in this dataset. Each occupied store-night's cost is spread uniformly over its own delivered orders; the ledger also explicitly creates zero-order cost entries for empty store-nights. A synthetic test checks a store operating for 56 nights with only one order, showing that all 56 nightly charges remain in the denominator-adjusted margin. Empty-night cost entries have no customer, experiment group or exact hour because none can be observed; they belong to the night band and operating date.

## Conclusion

Every city has negative fully allocated night contribution margin. Bengaluru is nearest break-even, and Hyderabad is the worst. Overall nights lose ₹631,513.43 under the stated cost model; the refund-adjusted sensitivity makes the losses larger. Day operations have positive contribution margin. This is a contribution-margin analysis, not company-wide net profit: costs not in the supplied sheet are excluded. Repeat behavior and experimental lift need separate causal analysis before a rollout decision.

Reproduce using `python -m src.economics` and inspect the SQL in `sql/unit_economics.sql`. The independent test recomputes cost totals using Python decimal arithmetic.
