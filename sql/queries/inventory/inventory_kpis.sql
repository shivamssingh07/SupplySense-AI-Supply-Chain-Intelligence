-- =============================================================================
-- CATEGORY: INVENTORY ANALYTICS
-- =============================================================================

-- Q001: Inventory value by category and warehouse
-- Business question: Where is working capital tied up in stock right now?
SELECT
    warehouse_name, category,
    COUNT(*)                              AS sku_count,
    SUM(on_hand_units)                    AS total_units_on_hand,
    ROUND(SUM(inventory_value_usd), 2)    AS total_inventory_value_usd
FROM vw_inventory_health
GROUP BY warehouse_name, category
ORDER BY total_inventory_value_usd DESC;

-- Q002: ABC classification summary (revenue-based)
-- Business question: What share of revenue and product count does each ABC tier represent?
SELECT
    abc_class,
    COUNT(*)                         AS product_count,
    ROUND(SUM(total_revenue), 2)     AS total_revenue,
    ROUND(100.0 * SUM(total_revenue) / SUM(SUM(total_revenue)) OVER (), 2) AS pct_of_total_revenue
FROM vw_product_abc_xyz
GROUP BY abc_class
ORDER BY abc_class;

-- Q003: ABC x XYZ inventory policy matrix
-- Business question: Which products need tight control (AX) vs simple reorder rules (CZ)?
SELECT
    abc_class, xyz_class, COUNT(*) AS product_count,
    CASE
        WHEN abc_class = 'A' AND xyz_class = 'X' THEN 'Tight control, automated reorder'
        WHEN abc_class = 'A' AND xyz_class = 'Z' THEN 'High-touch manual review, high buffer'
        WHEN abc_class = 'C' AND xyz_class = 'X' THEN 'Simple periodic reorder'
        ELSE 'Standard cycle count policy'
    END AS recommended_policy
FROM vw_product_abc_xyz
GROUP BY abc_class, xyz_class
ORDER BY abc_class, xyz_class;

-- Q004: Days of supply distribution by category
-- Business question: How many days of stock do we typically hold, by category?
SELECT
    category,
    ROUND(AVG(days_of_supply), 1)     AS avg_days_of_supply,
    ROUND(MEDIAN(days_of_supply), 1)  AS median_days_of_supply,
    ROUND(MIN(days_of_supply), 1)     AS min_days_of_supply,
    ROUND(MAX(days_of_supply), 1)     AS max_days_of_supply
FROM vw_inventory_health
WHERE days_of_supply IS NOT NULL
GROUP BY category
ORDER BY avg_days_of_supply;

-- Q005: SKUs currently below safety stock (stockout risk)
-- Business question: Which SKU/warehouse combinations need emergency replenishment today?
SELECT
    warehouse_name, product_id, category, abc_class,
    on_hand_units, safety_stock_units, reorder_point_units, days_of_supply
FROM vw_inventory_health
WHERE below_safety_stock_flag = 1
ORDER BY days_of_supply ASC NULLS LAST
LIMIT 200;

-- Q006: Reorder recommendation queue (below reorder point, not yet below safety stock)
-- Business question: What should procurement order this week?
SELECT
    warehouse_name, product_id, category,
    on_hand_units, reorder_point_units,
    (reorder_point_units - on_hand_units) AS units_below_reorder_point
FROM vw_inventory_health
WHERE reorder_flag = 1
ORDER BY units_below_reorder_point DESC
LIMIT 200;

-- Q007: Inventory turnover proxy by category (COGS / avg inventory value)
-- Business question: Which categories move fastest through the warehouse?
WITH cogs AS (
    SELECT p.category, SUM(oi.quantity * p.unit_cost) AS total_cogs
    FROM order_items oi JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.category
),
avg_inv AS (
    SELECT category, AVG(inventory_value_usd) AS avg_inventory_value
    FROM vw_inventory_health
    GROUP BY category
)
SELECT
    c.category, ROUND(c.total_cogs, 2) AS total_cogs,
    ROUND(a.avg_inventory_value, 2) AS avg_inventory_value,
    ROUND(c.total_cogs / NULLIF(a.avg_inventory_value, 0), 2) AS inventory_turnover_ratio
FROM cogs c JOIN avg_inv a ON a.category = c.category
ORDER BY inventory_turnover_ratio DESC;

-- Q008: Slow-moving vs fast-moving products (by units sold in trailing order history)
-- Business question: Which SKUs should be discounted/discontinued vs which need more stock?
WITH sales AS (
    SELECT product_id, SUM(quantity) AS units_sold
    FROM order_items GROUP BY product_id
)
SELECT
    p.product_id, p.product_name, p.category, p.abc_class,
    COALESCE(s.units_sold, 0) AS units_sold,
    CASE
        WHEN COALESCE(s.units_sold, 0) = 0 THEN 'No Sales'
        WHEN s.units_sold < (SELECT PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY units_sold) FROM sales) THEN 'Slow Moving'
        WHEN s.units_sold > (SELECT PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY units_sold) FROM sales) THEN 'Fast Moving'
        ELSE 'Normal'
    END AS movement_class
FROM products p
LEFT JOIN sales s ON s.product_id = p.product_id
ORDER BY units_sold DESC;

-- Q009: Inventory ageing proxy — snapshot age since last update, by warehouse
-- Business question: Which warehouses have the staleest inventory data / oldest stock cycles?
SELECT
    warehouse_name,
    ROUND(AVG(DATE_DIFF('day', last_updated, CURRENT_DATE)), 1) AS avg_days_since_update,
    COUNT(*) AS sku_count
FROM inventory i JOIN warehouses w ON w.warehouse_id = i.warehouse_id
GROUP BY warehouse_name
ORDER BY avg_days_since_update DESC;

-- Q010: Stockout incidence rate by category (share of SKU-warehouse combos with 0 on hand)
-- Business question: Which categories have the worst availability?
SELECT
    category,
    COUNT(*) AS total_positions,
    SUM(CASE WHEN on_hand_units = 0 THEN 1 ELSE 0 END) AS zero_stock_positions,
    ROUND(100.0 * SUM(CASE WHEN on_hand_units = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS stockout_rate_pct
FROM vw_inventory_health
GROUP BY category
ORDER BY stockout_rate_pct DESC;
