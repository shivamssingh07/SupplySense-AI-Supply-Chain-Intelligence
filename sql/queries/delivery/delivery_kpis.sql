-- =============================================================================
-- CATEGORY: DELIVERY & CUSTOMER EXPERIENCE ANALYTICS
-- =============================================================================

-- Q047: OTIF (On-Time-In-Full) rate by month
-- Business question: The single most important logistics KPI — trend over time.
SELECT
    SUBSTR(CAST(s.ship_date AS VARCHAR), 1, 7) AS ship_month,
    COUNT(*) AS total_shipments,
    SUM(CASE WHEN d.on_time_flag THEN 1 ELSE 0 END) AS on_time_shipments,
    ROUND(100.0 * SUM(CASE WHEN d.on_time_flag THEN 1 ELSE 0 END) / COUNT(*), 2) AS otif_pct
FROM shipments s
JOIN deliveries d ON d.shipment_id = s.shipment_id
GROUP BY ship_month
ORDER BY ship_month;

-- Q048: Perfect order rate proxy (delivered on time AND no return on any line item)
-- Business question: What share of orders had zero friction end-to-end?
WITH order_returns AS (
    SELECT DISTINCT oi.order_id
    FROM returns r JOIN order_items oi ON oi.order_item_id = r.order_item_id
),
order_delay AS (
    SELECT s.order_id, MIN(CASE WHEN d.on_time_flag THEN 1 ELSE 0 END) AS all_on_time
    FROM shipments s JOIN deliveries d ON d.shipment_id = s.shipment_id
    GROUP BY s.order_id
)
SELECT
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CASE WHEN od.all_on_time = 1 AND orr.order_id IS NULL THEN 1 ELSE 0 END) AS perfect_orders,
    ROUND(100.0 * SUM(CASE WHEN od.all_on_time = 1 AND orr.order_id IS NULL THEN 1 ELSE 0 END)
          / COUNT(DISTINCT o.order_id), 2) AS perfect_order_rate_pct
FROM orders o
LEFT JOIN order_delay od ON od.order_id = o.order_id
LEFT JOIN order_returns orr ON orr.order_id = o.order_id
WHERE o.order_status = 'Delivered';

-- Q049: Average delivery time by destination region
-- Business question: Which regions experience the slowest end-to-end delivery?
SELECT r.region_name,
       COUNT(*) AS deliveries,
       ROUND(AVG(DATE_DIFF('day', s.ship_date, d.actual_delivery_date)), 1) AS avg_delivery_days
FROM shipments s
JOIN deliveries d ON d.shipment_id = s.shipment_id
JOIN orders o ON o.order_id = s.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN regions r ON r.region_id = c.region_id
GROUP BY r.region_name
ORDER BY avg_delivery_days DESC
LIMIT 15;

-- Q050: Return rate and refund exposure by category
-- Business question: Which product categories cost us the most in returns?
SELECT p.category,
       COUNT(r.return_id) AS return_count,
       ROUND(SUM(r.refund_amount), 2) AS total_refund_amount,
       ROUND(100.0 * COUNT(r.return_id) / SUM(COUNT(r.return_id)) OVER (), 2) AS pct_of_all_returns
FROM returns r
JOIN order_items oi ON oi.order_item_id = r.order_item_id
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category
ORDER BY total_refund_amount DESC;

-- Q051: Return reason breakdown
-- Business question: Are returns mostly quality issues, logistics issues, or buyer's remorse?
SELECT return_reason, COUNT(*) AS return_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_returns
FROM returns
GROUP BY return_reason
ORDER BY return_count DESC;

-- Q052: Fill rate by category (units shipped vs units ordered, proxy via delivered orders)
-- Business question: How completely are we fulfilling demand from available stock?
SELECT p.category,
       SUM(oi.quantity) AS units_ordered,
       SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.quantity ELSE 0 END) AS units_fulfilled,
       ROUND(100.0 * SUM(CASE WHEN o.order_status = 'Delivered' THEN oi.quantity ELSE 0 END)
             / SUM(oi.quantity), 2) AS fill_rate_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN orders o ON o.order_id = oi.order_id
GROUP BY p.category
ORDER BY fill_rate_pct;

-- Q053: Late delivery root cause vs customer segment impact
-- Business question: Which customer segments are most exposed to delay risk?
SELECT o.segment,
       COUNT(*) AS shipments,
       ROUND(100.0 * AVG(CASE WHEN d.on_time_flag THEN 0 ELSE 1 END), 2) AS delay_rate_pct
FROM shipments s
JOIN deliveries d ON d.shipment_id = s.shipment_id
JOIN orders o ON o.order_id = s.order_id
GROUP BY o.segment
ORDER BY delay_rate_pct DESC;
