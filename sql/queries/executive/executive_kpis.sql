-- =============================================================================
-- CATEGORY: EXECUTIVE / NETWORK-WIDE KPIs
-- =============================================================================

-- Q060: Single-row executive KPI summary
-- Business question: The one query that would populate a CXO's KPI cards.
SELECT
    (SELECT COUNT(*) FROM orders) AS total_orders,
    (SELECT ROUND(SUM(line_total), 2) FROM order_items) AS total_revenue,
    (SELECT ROUND(100.0 * SUM(CASE WHEN on_time_flag THEN 1 ELSE 0 END) / COUNT(*), 2)
       FROM deliveries) AS network_otif_pct,
    (SELECT ROUND(AVG(reliability_score), 3) FROM suppliers) AS avg_supplier_reliability,
    (SELECT COUNT(*) FROM vw_inventory_health WHERE below_safety_stock_flag = 1) AS skus_below_safety_stock,
    (SELECT ROUND(SUM(inventory_value_usd), 2) FROM vw_inventory_health) AS total_inventory_value_usd,
    (SELECT ROUND(SUM(total_cost_usd), 2) FROM logistics_costs) AS total_logistics_cost_usd,
    (SELECT ROUND(SUM(refund_amount), 2) FROM returns) AS total_refund_exposure_usd;

-- Q061: Revenue vs logistics cost trend by month (margin pressure indicator)
-- Business question: Is freight cost eating into revenue growth?
WITH revenue AS (
    SELECT SUBSTR(CAST(o.order_date AS VARCHAR), 1, 7) AS month, SUM(oi.line_total) AS revenue
    FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY month
),
cost AS (
    SELECT SUBSTR(CAST(s.ship_date AS VARCHAR), 1, 7) AS month, SUM(lc.total_cost_usd) AS logistics_cost
    FROM shipments s JOIN logistics_costs lc ON lc.shipment_id = s.shipment_id
    GROUP BY month
)
SELECT r.month, ROUND(r.revenue, 2) AS revenue, ROUND(c.logistics_cost, 2) AS logistics_cost,
       ROUND(100.0 * c.logistics_cost / r.revenue, 2) AS logistics_cost_pct_of_revenue
FROM revenue r JOIN cost c ON c.month = r.month
ORDER BY r.month;

-- Q062: Network health scorecard by region (demand, delay, inventory risk in one view)
-- Business question: Which regions need executive attention this quarter?
WITH region_delay AS (
    SELECT r.region_id, r.region_name,
           ROUND(100.0 * AVG(CASE WHEN d.on_time_flag THEN 0 ELSE 1 END), 2) AS delay_rate_pct
    FROM shipments s
    JOIN deliveries d ON d.shipment_id = s.shipment_id
    JOIN orders o ON o.order_id = s.order_id
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN regions r ON r.region_id = c.region_id
    GROUP BY r.region_id, r.region_name
),
region_demand AS (
    SELECT region_id, SUM(demand_units) AS total_demand
    FROM demand_history GROUP BY region_id
)
SELECT rd.region_name, rd.delay_rate_pct, COALESCE(dm.total_demand, 0) AS total_demand
FROM region_delay rd
LEFT JOIN region_demand dm ON dm.region_id = rd.region_id
ORDER BY rd.delay_rate_pct DESC
LIMIT 15;

-- Q063: Year-over-year executive comparison
-- Business question: The board-meeting question — are we better or worse than last year?
WITH yearly AS (
    SELECT SUBSTR(CAST(o.order_date AS VARCHAR), 1, 4) AS yr,
           COUNT(DISTINCT o.order_id) AS orders,
           SUM(oi.line_total) AS revenue
    FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY yr
)
SELECT yr, orders, ROUND(revenue, 2) AS revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY yr)) / LAG(revenue) OVER (ORDER BY yr), 2) AS revenue_yoy_pct
FROM yearly
ORDER BY yr;

-- Q064: Top 10 business risks ranked by potential financial exposure
-- Business question: What should the CXO worry about most this week?
SELECT 'Supplier Risk' AS risk_category, s.supplier_name AS entity,
       s.total_risk_financial_impact AS exposure_usd
FROM vw_supplier_performance s
WHERE s.total_risk_financial_impact > 0
UNION ALL
SELECT 'Inventory Stockout Risk', CAST(product_id AS VARCHAR),
       inventory_value_usd
FROM vw_inventory_health WHERE below_safety_stock_flag = 1
ORDER BY exposure_usd DESC
LIMIT 10;
