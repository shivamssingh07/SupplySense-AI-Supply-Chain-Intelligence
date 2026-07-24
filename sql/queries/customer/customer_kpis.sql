-- =============================================================================
-- CATEGORY: CUSTOMER ORDER ANALYTICS
-- =============================================================================

-- Q054: Customer lifetime value proxy (total revenue per customer)
-- Business question: Who are our highest-value customers?
SELECT c.customer_id, c.customer_name, c.segment,
       COUNT(DISTINCT o.order_id) AS order_count,
       ROUND(SUM(oi.line_total), 2) AS lifetime_revenue
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY c.customer_id, c.customer_name, c.segment
ORDER BY lifetime_revenue DESC
LIMIT 25;

-- Q055: Average order value by segment
-- Business question: Which segment generates the highest-value baskets?
SELECT o.segment,
       COUNT(DISTINCT o.order_id) AS order_count,
       ROUND(SUM(oi.line_total) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.segment
ORDER BY avg_order_value DESC;

-- Q056: Order status distribution
-- Business question: What share of orders are in each lifecycle state right now?
SELECT order_status, COUNT(*) AS order_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders
FROM orders
GROUP BY order_status
ORDER BY order_count DESC;

-- Q057: New customer acquisition trend by year
-- Business question: Is our customer base growing?
SELECT SUBSTR(CAST(signup_date AS VARCHAR), 1, 4) AS signup_year,
       COUNT(*) AS new_customers
FROM customers
GROUP BY signup_year
ORDER BY signup_year;

-- Q058: Cross-category purchase behavior (customers buying from 3+ categories)
-- Business question: How many customers are diversified purchasers vs single-category buyers?
WITH customer_categories AS (
    SELECT o.customer_id, COUNT(DISTINCT p.category) AS category_count
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY o.customer_id
)
SELECT
    CASE WHEN category_count = 1 THEN '1 category'
         WHEN category_count BETWEEN 2 AND 3 THEN '2-3 categories'
         ELSE '4+ categories' END AS diversification,
    COUNT(*) AS customer_count
FROM customer_categories
GROUP BY diversification
ORDER BY customer_count DESC;

-- Q059: Order frequency distribution (one-time vs repeat customers)
-- Business question: What share of revenue comes from repeat buyers?
WITH order_counts AS (
    SELECT customer_id, COUNT(*) AS n_orders FROM orders GROUP BY customer_id
)
SELECT
    CASE WHEN n_orders = 1 THEN 'One-time' ELSE 'Repeat' END AS customer_type,
    COUNT(*) AS customer_count
FROM order_counts
GROUP BY customer_type;
