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
