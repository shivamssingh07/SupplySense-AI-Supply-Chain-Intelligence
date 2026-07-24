-- =============================================================================
-- CATEGORY: DEMAND & SALES ANALYTICS
-- =============================================================================

-- Q025: Monthly demand trend by category
-- Business question: How is demand trending month over month, by category?
SELECT
    dh.month, p.category,
    ROUND(SUM(dh.demand_units), 1) AS total_demand_units
FROM demand_history dh
JOIN products p ON p.product_id = dh.product_id
GROUP BY dh.month, p.category
ORDER BY dh.month, p.category;

-- Q026: Seasonality index by category (month avg vs category annual avg)
-- Business question: Which months are structurally high/low demand per category?
WITH monthly AS (
    SELECT p.category, SUBSTR(dh.month, 6, 2) AS calendar_month, AVG(dh.demand_units) AS avg_demand
    FROM demand_history dh JOIN products p ON p.product_id = dh.product_id
    GROUP BY p.category, calendar_month
),
category_avg AS (
    SELECT category, AVG(avg_demand) AS annual_avg FROM monthly GROUP BY category
)
SELECT m.category, m.calendar_month,
       ROUND(m.avg_demand, 1) AS avg_demand,
       ROUND(m.avg_demand / c.annual_avg, 2) AS seasonality_index
FROM monthly m JOIN category_avg c ON c.category = m.category
ORDER BY m.category, m.calendar_month;

-- Q027: Top 20 SKUs by order volume
-- Business question: What are our best-selling products?
SELECT p.product_id, p.product_name, p.category,
       SUM(oi.quantity) AS units_sold, ROUND(SUM(oi.line_total), 2) AS revenue
FROM order_items oi JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY units_sold DESC
LIMIT 20;

-- Q028: Bottom 20 SKUs by order volume (candidates for discontinuation review)
SELECT p.product_id, p.product_name, p.category,
       SUM(oi.quantity) AS units_sold, ROUND(SUM(oi.line_total), 2) AS revenue
FROM order_items oi JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY units_sold ASC
LIMIT 20;

-- Q029: Demand growth rate year-over-year by category
-- Business question: Which categories are growing vs shrinking?
WITH yearly AS (
    SELECT p.category, SUBSTR(dh.month, 1, 4) AS yr, SUM(dh.demand_units) AS total_demand
    FROM demand_history dh JOIN products p ON p.product_id = dh.product_id
    GROUP BY p.category, yr
)
SELECT category, yr, total_demand,
       ROUND(100.0 * (total_demand - LAG(total_demand) OVER (PARTITION BY category ORDER BY yr))
             / NULLIF(LAG(total_demand) OVER (PARTITION BY category ORDER BY yr), 0), 2) AS yoy_growth_pct
FROM yearly
ORDER BY category, yr;

-- Q030: Holiday-window demand uplift
-- Business question: How much does demand actually spike around holidays?
WITH holiday_dates AS (
    SELECT DISTINCT date FROM holiday_calendar
),
order_daily AS (
    SELECT order_date AS d, COUNT(*) AS order_count FROM orders GROUP BY order_date
)
SELECT
    CASE WHEN od.d IN (SELECT date FROM holiday_dates) THEN 'Holiday' ELSE 'Non-Holiday' END AS day_type,
    ROUND(AVG(od.order_count), 1) AS avg_daily_orders
FROM order_daily od
GROUP BY day_type;

-- Q031: Customer segment demand mix
-- Business question: How does order behavior differ across Enterprise/SMB/Retail/Marketplace?
SELECT segment,
       COUNT(DISTINCT order_id) AS order_count,
       ROUND(AVG(line_total), 2) AS avg_line_value,
       ROUND(SUM(line_total), 2) AS total_revenue
FROM vw_order_revenue
GROUP BY segment
ORDER BY total_revenue DESC;

-- Q032: Regional demand concentration
-- Business question: Which regions drive the most demand, and how concentrated is it?
SELECT r.region_name,
       SUM(dh.demand_units) AS total_demand,
       ROUND(100.0 * SUM(dh.demand_units) / SUM(SUM(dh.demand_units)) OVER (), 2) AS pct_of_total_demand
FROM demand_history dh JOIN regions r ON r.region_id = dh.region_id
GROUP BY r.region_name
ORDER BY total_demand DESC
LIMIT 15;
