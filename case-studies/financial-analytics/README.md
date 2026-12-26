# Enterprise Financial Analytics Pipeline

An independent portfolio case study by Elaheh Beheshti, inspired by enterprise construction reporting challenges. All records are **synthetic**; no employer data, code, or confidential business figures were used.

## Business question
How can a project controller reconcile posted ERP costs with the latest approved project estimate, while retaining costs with no budget and budgets without posted costs?

## Architecture
```
Synthetic ERP transaction CSV -> validated ordinal dates -> daily actual fact --+
                                                                             +-> project/cost mart -> CSV + dashboard
Budget lines + revision headers -> latest approved project snapshot ---------+
Project and cost code dimensions ---------------------------------------------+
```

| Source | Grain |
| --- | --- |
| ERP transactions | One transaction ID, project, cost code, JDE CYYDDD date, signed cents |
| Budget revision headers | One revision per project, submission and approval dates |
| Budget lines | One project/revision/cost code |
| Daily actual fact | Project/cost code/date |
| Reporting mart | Project/cost code as of 2026-04-30 |

The loader validates keys and dates, SQLite converts CYYDDD to calendar dates, and SQL aggregates transactions BEFORE joining. ROW_NUMBER selects a complete approved revision per project, excluding drafts and approvals after the reporting cutoff; ranks eligible revisions by submission date and revision number. A union of actual and budget keys preserves unmatched rows. Integer cents avoid floating point errors during accounting aggregation.

**Variance = approved budget minus posted actuals.** Positive means remaining budget, negative means posted costs exceed budget. The budget is full-project, not time-phased; remaining budget is neither savings nor an estimate at completion. A zero on one side of an unmatched row means no source record, not necessarily a genuine zero estimate.

## Reproduce
Requires Python 3 with built-in SQLite (no packages).
```sh
python3 generate_data.py
python3 -m unittest -v
python3 build.py
python3 -m http.server 8000
```
Open http://localhost:8000/. The dashboard uses the generated JSON, not hard-coded KPI values. The CSV files in output/ can also be imported into Power BI. The SQL is SQLite dialect; the approach is portable to SQL Server.

### Power BI extension
Import output/project_cost_mart.csv with a numeric type for the cents columns. Example DAX:
```dax
Actual Cost = DIVIDE(SUM('project_cost_mart'[actual_cents]), 100)
Approved Budget = DIVIDE(SUM('project_cost_mart'[budget_cents]), 100)
Remaining Budget = [Approved Budget] - [Actual Cost]
Budget Consumed % = DIVIDE([Actual Cost], [Approved Budget])
```
For a production star schema, use the source project and cost-code dimensions and separate daily actual and budget facts. Do not join the daily actual fact directly to the budget fact. This repository provides a browser-based report, not a Power BI .pbix.

## Validation
Nine unit tests cover key constraints, leap-year dates, snapshot selection, future approvals, signed credits, daily aggregation and a deliberately incorrect join. Eleven build-time checks reconcile actual and approved budget amounts to independent Python references, confirm source grain and retained exceptions, and compare date conversions. The fixed fixture has one actual-only and one budget-only key.

## Limitations
Small deterministic dataset, one reporting cutoff, USD only, complete replacement budget snapshots. No real ERP connectivity, currency conversion, commitments, earned value, security policies, or production deployment. A real implementation would incorporate these with domain-specific validation.
