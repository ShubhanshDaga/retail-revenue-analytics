-- Data quality reconciliation: raw rows, retained rows and excluded rows
SELECT (SELECT COUNT(*) FROM orders_raw) AS raw_rows,
       (SELECT COUNT(*) FROM orders_clean) AS valid_orders,
       (SELECT COUNT(*) FROM orders_raw) - (SELECT COUNT(*) FROM orders_clean) AS excluded_rows;
-- Executive KPI summary
SELECT COUNT(*) AS orders, SUM(quantity) AS units,
       SUM(revenue_inr) AS revenue_inr, SUM(profit_inr) AS profit_inr,
       ROUND(100.0*SUM(profit_inr)/NULLIF(SUM(revenue_inr),0),2) AS margin_pct,
       ROUND(1.0*SUM(revenue_inr)/NULLIF(COUNT(*),0),2) AS aov_inr
FROM sales_enriched;
-- Monthly performance and month-over-month revenue change
WITH monthly AS (
 SELECT substr(order_date,1,7) AS month, COUNT(*) AS orders,
 SUM(revenue_inr) AS revenue_inr, SUM(profit_inr) AS profit_inr
 FROM sales_enriched GROUP BY 1
), prev AS (
 SELECT *, LAG(revenue_inr) OVER(ORDER BY month) AS prev_revenue FROM monthly
)
SELECT month, orders, revenue_inr, profit_inr,
 ROUND(100.0*(revenue_inr-prev_revenue)/NULLIF(prev_revenue,0),2) AS mom_pct
FROM prev ORDER BY month;
-- Regional/category performance, with category rankings within each region
WITH agg AS (
 SELECT region, category, COUNT(*) AS orders, SUM(revenue_inr) AS revenue_inr,
 SUM(profit_inr) AS profit_inr FROM sales_enriched GROUP BY region, category
)
SELECT *, DENSE_RANK() OVER(PARTITION BY region ORDER BY revenue_inr DESC) AS rank_in_region
FROM agg ORDER BY region, rank_in_region;
-- Repeat customer behavior
WITH customer_orders AS (
 SELECT customer_id, COUNT(*) AS orders, SUM(revenue_inr) AS revenue_inr
 FROM sales_enriched GROUP BY customer_id
)
SELECT CASE WHEN orders=1 THEN 'Single purchase' ELSE 'Repeat purchase' END AS cohort,
 COUNT(*) AS customers, SUM(revenue_inr) AS revenue_inr
FROM customer_orders GROUP BY 1;
