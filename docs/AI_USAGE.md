# AI usage and verification log

| Task | AI assistance | Validation status |
| --- | --- | --- |
| Initial project setup | Suggested architecture, tooling and repository scaffold | Repository and environment verification in progress |
| Preliminary data profiling | Inspected archive contents and counted raw rows and exact duplicates | Final cleaning audit pending |

Record specific errors and corrections as they occur; do not imply that unverified outputs are validated.

## Verified correction: DuckDB relation API

During environment smoke testing, AI suggested `duckdb.sql(...).fetchone()`.
DuckDB 2.0.1 raised an AttributeError because the relation no longer supports
that method. Replacing it with `fetchall()` and reading the single result row
verified the count of 340,249 raw records against the earlier independent
Python CSV count. This is a real tooling error, not a business-analysis error.

## Cleaning decision: duplicate detection

The initial inspection counted 1,133 exact row duplicates. That is a useful
diagnostic but insufficient for Q10. Comparing records sharing the same event
ID revealed 2,569 additional duplicates differing by city spelling and/or
UTC/IST encoding. Normalizing both fields before deduplicating produced 3,702
total removals. The independent CSV test deduplicates by ID and checks that
canonicalized attributes agree, corroborating the SQL result. The raw UTC row
count is taken before any deduplication.

## Experiment statistical verification

AI implemented Welch intervals on customer-level outcomes and delta-method
influence scores for order-weighted ratios. Tests compare the Welch result
against scipy's independent t-test, check ratio weighting, and reconcile the
eight weekly frequencies to the overall experiment counts. The initial report
printed an underflowed floating-point p-value as 0 for the largest test
statistic; this was corrected to report a bound (<1e-300), not an impossible
claim of exact zero probability. Allocated fixed-cost outcomes are explicitly
qualified as conditional/descriptive because store costs are shared.
