-- =============================================================================
-- CATEGORY: PROCUREMENT ANALYTICS
-- =============================================================================

-- Q041: PO cycle time (order date to expected delivery) by supplier category
-- Business question: Which supplier categories have the longest procurement cycles?
SELECT s.category,
       ROUND(AVG(DATE_DIFF('day', po.order_date, po.expected_delivery_date)), 1) AS avg_cycle_time_days
FROM purchase_orders po JOIN suppliers s ON s.supplier_id = po.supplier_id
GROUP BY s.category
ORDER BY avg_cycle_time_days DESC;

-- Q042: PO fulfillment rate trend by quarter
-- Business question: Is our procurement reliability improving or degrading over time?
SELECT
    SUBSTR(CAST(order_date AS VARCHAR), 1, 4) || '-Q' ||
    CAST(((CAST(SUBSTR(CAST(order_date AS VARCHAR), 6, 2) AS INT) - 1) / 3) + 1 AS VARCHAR) AS quarter,
    COUNT(*) AS total_pos,
    ROUND(100.0 * SUM(CASE WHEN status = 'Fulfilled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS fulfillment_rate_pct
FROM purchase_orders
GROUP BY quarter
ORDER BY quarter;

-- Q043: Procurement spend by category and quarter
-- Business question: Where is procurement budget actually going, and when?
SELECT
    s.category,
    SUBSTR(CAST(po.order_date AS VARCHAR), 1, 4) AS year,
    ROUND(SUM(poi.line_total), 2) AS total_spend
FROM purchase_order_items poi
JOIN purchase_orders po ON po.po_id = poi.po_id
JOIN suppliers s ON s.supplier_id = po.supplier_id
GROUP BY s.category, year
ORDER BY year, total_spend DESC;

-- Q044: Cost variance — actual PO unit cost vs product master unit cost
-- Business question: Are we paying more than expected for certain SKUs?
SELECT p.product_id, p.product_name,
       p.unit_cost AS master_unit_cost,
       ROUND(AVG(poi.unit_cost), 2) AS avg_po_unit_cost,
       ROUND(AVG(poi.unit_cost) - p.unit_cost, 2) AS cost_variance
FROM purchase_order_items poi JOIN products p ON p.product_id = poi.product_id
GROUP BY p.product_id, p.product_name, p.unit_cost
HAVING ABS(AVG(poi.unit_cost) - p.unit_cost) > 1
ORDER BY cost_variance DESC
LIMIT 25;

-- Q045: PO line count and value distribution by warehouse (receiving load)
-- Business question: Which warehouses are absorbing the most inbound PO volume?
SELECT w.warehouse_name,
       COUNT(DISTINCT po.po_id) AS po_count,
       ROUND(SUM(poi.line_total), 2) AS total_inbound_value
FROM purchase_orders po
JOIN warehouses w ON w.warehouse_id = po.warehouse_id
JOIN purchase_order_items poi ON poi.po_id = po.po_id
GROUP BY w.warehouse_name
ORDER BY total_inbound_value DESC;

-- Q046: Cancelled PO analysis — value lost to cancellations by supplier risk tier
-- Business question: How much procurement value is lost to cancellations, and from whom?
SELECT s.risk_tier,
       COUNT(*) AS cancelled_pos,
       ROUND(SUM(poi.line_total), 2) AS cancelled_value
FROM purchase_orders po
JOIN suppliers s ON s.supplier_id = po.supplier_id
JOIN purchase_order_items poi ON poi.po_id = po.po_id
WHERE po.status = 'Cancelled'
GROUP BY s.risk_tier
ORDER BY cancelled_value DESC;
