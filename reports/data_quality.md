# M1 — Data quality audit

Source: official Zippto Night Owl v1.1. Reproduce with `python -m src.cleaning`; the machine-readable results are written to `data/processed/data_quality.json` and cleaned tables to Parquet.

## Audit and decisions

| Issue | Before (rows) | After / treatment |
|---|---:|---|
| Raw order events | 340,249 | 336,547 unique normalized events |
| Exact duplicate rows | 1,133 | 0 |
| Additional representation duplicates | 2,569 | 0 after city and timezone normalization |
| **Total duplicate rows removed** | **3,702** | **0 duplicate IDs** |
| Noncanonical city spellings | 102,359 | 0; case, spaces and aliases mapped to four canonical cities |
| UTC timestamp rows | 102,224 | Converted to local IST; all event timestamps stored as naive IST |
| UTC rows whose day/night label changes with conversion | 17,710 | Classified only after converting timestamps |
| Test rows | 917 raw, 900 unique | 0 in analytical orders |
| Cancelled non-test orders | 8,661 unique | 0 in analytical orders |
| Refund event rows | 10,128 raw, 10,005 unique | Matched to original delivered orders; 0 standalone refund rows in analytical orders |
| Missing delivery duration | 18,921 raw | 0 in analytical orders; legitimate for cancellations/refunds |
| Missing promo code | 280,899 raw | 259,991 analytical rows; absence of promo is valid, not imputed |
| **Delivered orders** | 321,328 raw status rows (includes test and duplicates) | **316,981 valid delivered orders** |

Counts in the issue table can overlap; do not sum them as independent removals. The sequential reconciliation is:

```
340,249 raw events
 -3,702 duplicated events
    =336,547 unique normalized events
   -900 test events
 -8,661 cancelled non-test events
 -10,005 refund events (retained in a separate linked table)
    =316,981 analytical delivered orders
```

### City aliases

Bengaluru: Bengaluru, Bangalore, BLR, lowercase/whitespace variants. Mumbai: Mumbai, Bombay, lowercase variants. Gurugram: Gurugram, Gurgaon, lowercase variants. Hyderabad: Hyderabad, Hyd, lowercase/whitespace variants. Store dimension independently validates every delivered order's city.

### Time and observation windows

Parse `legacy_pos` values ending in Z as UTC and add 330 minutes; parse `app` values as naive IST. Never rely on the computer timezone. Night is the half-open interval [00:00, 04:00) IST; post-launch starts 2026-09-28 00:00 IST. Delivered order dates span 2026-08-03 to 2026-11-22; 36 refund events arrive after the observation window and are still reconciled to their original orders. All refunds supplied in the extract are included, attributed to the original order time rather than the refund event time. This is an explicit interpretation of net GMV and avoids losing late-arriving refunds.

### Deduplication and refunds

A duplicate order event can be identical except for a city alias, UTC/IST representation or source-system tag. Canonicalize first and then select distinct canonical events. A hard validation rejects remaining conflicting event IDs. Refund IDs end in -R; remove only that terminal suffix to locate the original order ID. Sum positive refund magnitudes, subtract from original GMV, and retain original GMV separately. Do not count refunds as new orders. Original orders and refunds reconcile exactly, with no orphan refunds or negative net GMV.

### Validation

Zero failures for timestamp/city parsing, conflicting IDs, duplicate analytical IDs, missing dimensions, inconsistent store/rider cities, invalid delivered monetary/duration values, unmatched refunds, refund GMV reconciliation, night orders at disabled stores after launch, dimension key uniqueness and delivered-count reconciliation.

The automated tests additionally compare the DuckDB result with an independent Python CSV implementation using store-city lookup, datetime conversion, order-ID deduplication and decimal arithmetic. A synthetic test covers midnight launch, 04:00 boundary, representation duplicates, refund linkage, test/cancelled filtering and on-time equality.

The full raw data and processed row-level records are excluded from Git. This aggregate audit contains no customer-level information.
