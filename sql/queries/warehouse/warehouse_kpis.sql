-- =============================================================================
-- CATEGORY: WAREHOUSE ANALYTICS
-- =============================================================================

-- Q011: Warehouse utilization % (stored units vs capacity)
-- Business question: Which warehouses are near capacity and need overflow planning?
SELECT
    w.warehouse_id, w.warehouse_name, w.warehouse_type, w.capacity_units,
    SUM(i.on_hand_units) AS total_units_stored,
    ROUND(100.0 * SUM(i.on_hand_units) / w.capacity_units, 2) AS utilization_pct
FROM warehouses w
JOIN inventory i ON i.warehouse_id = w.warehouse_id
GROUP BY w.warehouse_id, w.warehouse_name, w.warehouse_type, w.capacity_units
ORDER BY utilization_pct DESC;

-- Q012: Warehouse order-fulfillment volume (orders shipped from each warehouse)
-- Business question: Which warehouses are the busiest fulfillment hubs?
SELECT
    w.warehouse_name,
    COUNT(DISTINCT o.order_id) AS orders_fulfilled,
    COUNT(DISTINCT o.customer_id) AS unique_customers_served
FROM warehouses w
JOIN orders o ON o.warehouse_id = w.warehouse_id
GROUP BY w.warehouse_name
ORDER BY orders_fulfilled DESC;

-- Q013: Warehouse productivity — shipments per employee
-- Business question: How does labor productivity compare across warehouses?
WITH shipment_counts AS (
    SELECT warehouse_id, COUNT(*) AS shipment_count
    FROM shipments GROUP BY warehouse_id
),
employee_counts AS (
    SELECT warehouse_id, COUNT(*) AS employee_count
    FROM employees GROUP BY warehouse_id
)
SELECT
    w.warehouse_name,
    COALESCE(sc.shipment_count, 0) AS shipment_count,
    COALESCE(ec.employee_count, 0) AS employee_count,
    ROUND(COALESCE(sc.shipment_count, 0) * 1.0 / NULLIF(ec.employee_count, 0), 1) AS shipments_per_employee
FROM warehouses w
LEFT JOIN shipment_counts sc ON sc.warehouse_id = w.warehouse_id
LEFT JOIN employee_counts ec ON ec.warehouse_id = w.warehouse_id
ORDER BY shipments_per_employee DESC NULLS LAST;

-- Q014: Warehouse type performance comparison (Cold Storage vs Distribution Center, etc.)
-- Business question: Do certain facility types have systematically different delay/cost profiles?
SELECT
    w.warehouse_type,
    COUNT(DISTINCT s.shipment_id) AS shipments,
    ROUND(100.0 * AVG(CASE WHEN sp.on_time_flag THEN 1 ELSE 0 END), 2) AS on_time_pct,
    ROUND(AVG(sp.total_cost_usd), 2) AS avg_shipment_cost_usd
FROM warehouses w
JOIN shipments s ON s.warehouse_id = w.warehouse_id
JOIN vw_shipment_performance sp ON sp.shipment_id = s.shipment_id
GROUP BY w.warehouse_type
ORDER BY on_time_pct DESC;

-- Q015: Warehouse sensor alert frequency (cold-chain / environment risk)
-- Business question: Which warehouses have the most temperature/humidity excursions?
SELECT
    w.warehouse_name, w.warehouse_type,
    COUNT(*) AS total_readings,
    SUM(CASE WHEN ws.alert_flag THEN 1 ELSE 0 END) AS alert_readings,
    ROUND(100.0 * SUM(CASE WHEN ws.alert_flag THEN 1 ELSE 0 END) / COUNT(*), 2) AS alert_rate_pct
FROM warehouse_sensors ws
JOIN warehouses w ON w.warehouse_id = ws.warehouse_id
GROUP BY w.warehouse_name, w.warehouse_type
ORDER BY alert_rate_pct DESC;

-- Q016: Warehouse capacity headroom ranking
-- Business question: Which warehouses have the most spare capacity to absorb network rebalancing?
SELECT
    w.warehouse_name, w.capacity_units,
    SUM(i.on_hand_units) AS units_stored,
    w.capacity_units - SUM(i.on_hand_units) AS headroom_units
FROM warehouses w
JOIN inventory i ON i.warehouse_id = w.warehouse_id
GROUP BY w.warehouse_name, w.capacity_units
ORDER BY headroom_units DESC;
