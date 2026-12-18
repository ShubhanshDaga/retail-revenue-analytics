"""Generate reproducible, entirely synthetic retail data and execute SQLite analysis."""
from pathlib import Path
import csv, sqlite3, random
from datetime import date, timedelta
SCHEMA_SQL = """PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS products (
 product_id TEXT PRIMARY KEY, product_name TEXT NOT NULL, category TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS customers (
 customer_id TEXT PRIMARY KEY, region TEXT NOT NULL, segment TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders_raw (
 order_id TEXT, order_date TEXT, customer_id TEXT, product_id TEXT,
 quantity INTEGER, unit_price_inr INTEGER, unit_cost_inr INTEGER
);
CREATE VIEW IF NOT EXISTS orders_clean AS
WITH checked AS (
 SELECT r.*, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY r.rowid) AS duplicate_rank
 FROM orders_raw r
 JOIN customers c ON c.customer_id = r.customer_id
 JOIN products p ON p.product_id = r.product_id
 WHERE quantity > 0 AND unit_price_inr > 0 AND unit_cost_inr >= 0
   AND date(order_date) IS NOT NULL AND order_id IS NOT NULL AND order_id <> ''
)
SELECT order_id, order_date, customer_id, product_id, quantity, unit_price_inr, unit_cost_inr,
 quantity * unit_price_inr AS revenue_inr, quantity * (unit_price_inr - unit_cost_inr) AS profit_inr
FROM checked WHERE duplicate_rank = 1;
CREATE VIEW IF NOT EXISTS sales_enriched AS
SELECT o.*, c.region, c.segment, p.product_name, p.category
FROM orders_clean o JOIN customers c USING(customer_id) JOIN products p USING(product_id);
"""

ANALYSIS_SQL = """-- Data quality reconciliation: raw rows, retained rows and excluded rows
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
"""

ROOT=Path(__file__).resolve().parent
for folder in ('data','outputs'): (ROOT/folder).mkdir(exist_ok=True)
rng=random.Random(42)
products=[('P01','Keyboard','Electronics'),('P02','Mouse','Electronics'),('P03','Headphones','Electronics'),('P04','Desk lamp','Home'),('P05','Storage box','Home'),('P06','Notebook','Stationery'),('P07','Pen set','Stationery'),('P08','Backpack','Accessories')]
price=[1299,699,2499,1099,499,179,249,1499]
customers=[(f'C{i:04}',rng.choice(['North','East','West','South']),rng.choice(['Consumer','Corporate','Small business'])) for i in range(1,401)]
orders=[]
for i in range(1,2501):
 j=rng.randrange(len(products)); day=date(2025,1,1)+timedelta(days=rng.randrange(365))
 p=price[j]; cost=round(p*rng.uniform(.55,.83))
 orders.append((f'O{i:05}',str(day),rng.choice(customers)[0],products[j][0],rng.randint(1,5),p,cost))
orders.extend(orders[:30])
for i in range(12): orders.append((f'INVALID{i:02}','2025-08-02',customers[0][0],products[0][0],0,100,50))
files=[('products', ['product_id','product_name','category'],products),('customers',['customer_id','region','segment'],customers),('orders_raw',['order_id','order_date','customer_id','product_id','quantity','unit_price_inr','unit_cost_inr'],orders)]
def csv_save(path,cols,rows):
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f); w.writerow(cols); w.writerows(rows)
db=ROOT/'outputs'/'retail.sqlite'
if db.exists(): db.unlink()
conn=sqlite3.connect(db)
conn.executescript(SCHEMA_SQL)
for name, cols, rows in files:
 csv_save(ROOT/'data'/(name+'.csv'),cols,rows)
 conn.executemany(f'INSERT INTO {name} VALUES ({",".join(["?"]*len(cols))})',rows)
conn.commit()
assert conn.execute('SELECT COUNT(*) FROM orders_raw').fetchone()[0]==2542
assert conn.execute('SELECT COUNT(*) FROM orders_clean').fetchone()[0]==2500
assert conn.execute('SELECT COUNT(DISTINCT order_id) FROM orders_clean').fetchone()[0]==2500
for name,query in zip(['quality','executive_kpis','monthly_performance','regional_category','customer_cohorts'],ANALYSIS_SQL.split(';')):
 if query.strip():
  cur=conn.execute(query); csv_save(ROOT/'outputs'/(name+'.csv'),[c[0] for c in cur.description],cur.fetchall())
cur=conn.execute('SELECT * FROM sales_enriched ORDER BY order_date,order_id')
csv_save(ROOT/'outputs'/'sales_clean.csv',[c[0] for c in cur.description],cur.fetchall())
conn.close()
print('Verified 2,542 raw records; 2,500 clean orders; 42 excluded. Outputs regenerated.')
