# Retail Revenue & Customer Analytics

A reproducible SQL and Python portfolio project focused on retail revenue, data quality and management reporting. This is an AI-assisted learning project using generated synthetic data, not actual customer transactions.

## Business question
How can a retail team establish trustworthy sales KPIs, monitor revenue and profitability, and identify performance by month, region and customer cohort?

## Results (synthetic example)

| KPI | Result |
|---|---:|
| Raw records | 2,542 |
| Valid unique orders | 2,500 |
| Duplicate / invalid records excluded | 42 |
| Total sales | INR 7,499,821 |
| Gross profit | INR 2,319,762 |
| Gross margin | 30.93% |
| Average order value | INR 2,999.93 |

## Technical workflow
1. Generate three relational source tables: orders, customers and products.
2. Validate positive quantities, valid dates and referential keys; use ROW_NUMBER and a CTE to remove duplicate order IDs.
3. Build enriched sales reporting with joins and calculated revenue/profit.
4. Extract KPI totals, monthly growth with LAG, region/category rankings with DENSE_RANK and repeat-purchase cohorts.
5. Reconcile row counts and export report-ready CSVs for Excel or Power BI.

## Files
- `retail_analytics.py` — complete runnable Python script with SQLite schema, data validation and SQL analysis embedded.
- `analysis.sql` — standalone analytical queries to review separately.
- The script regenerates three synthetic input CSVs, a SQLite database, cleaned orders and five reporting extracts. The generated records are intentionally not stored in the repository.

## Reproduce
With Python 3.8+ and SQLite 3.25+, run:

```bash
python retail_analytics.py
```

The script generates the local data and outputs folders, executes SQL and verifies 2,500 unique valid orders. No third-party packages are required. Output includes `executive_kpis.csv`, `quality.csv`, `monthly_performance.csv`, `regional_category.csv`, `customer_cohorts.csv` and `sales_clean.csv`, suitable for Excel or Power BI.

## Learning references
[Microsoft SQL Server AdventureWorks samples](https://github.com/Microsoft/sql-server-samples/blob/master/samples/databases/adventure-works/README.md?plain=1) and [Microsoft Power BI sample reports](https://github.com/microsoft/powerbi-desktop-samples) (reference examples only; not copied).

Personal practice and validation are in progress.
