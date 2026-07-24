-- =============================================================================
-- CATEGORY: TRANSPORTATION & LOGISTICS ANALYTICS
-- =============================================================================

-- Q033: Cost per shipment by carrier
-- Business question: Which carriers are most cost-efficient?
SELECT carrier_name, carrier_mode,
       COUNT(*) AS shipment_count,
       ROUND(AVG(total_cost_usd), 2) AS avg_cost_per_shipment,
       ROUND(AVG(total_cost_usd / NULLIF(distance_km, 0)), 3) AS avg_cost_per_km
FROM vw_shipment_performance
GROUP BY carrier_name, carrier_mode
ORDER BY avg_cost_per_shipment DESC;

-- Q034: On-time rate by carrier (actual, not just self-reported)
-- Business question: Which carriers should we actually keep using?
SELECT carrier_name, carrier_mode,
       COUNT(*) AS shipments,
       ROUND(100.0 * AVG(CASE WHEN on_time_flag THEN 1 ELSE 0 END), 2) AS actual_on_time_pct,
       ROUND(carrier_historical_on_time_rate * 100, 2) AS self_reported_on_time_pct
FROM vw_shipment_performance
WHERE delivery_status IS NOT NULL
GROUP BY carrier_name, carrier_mode, carrier_historical_on_time_rate
ORDER BY actual_on_time_pct DESC;

-- Q035: Transportation mode cost/speed tradeoff
-- Business question: What's the cost-vs-speed profile of each shipping mode?
SELECT carrier_mode,
       ROUND(AVG(distance_km), 0) AS avg_distance_km,
       ROUND(AVG(total_cost_usd), 2) AS avg_cost_usd,
       ROUND(AVG(DATE_DIFF('day', ship_date, actual_delivery_date)), 1) AS avg_transit_days
FROM vw_shipment_performance
WHERE actual_delivery_date IS NOT NULL
GROUP BY carrier_mode
ORDER BY avg_transit_days;

-- Q036: Delay reason breakdown
-- Business question: What's actually causing shipment delays across the network?
SELECT delay_reason, COUNT(*) AS occurrences,
       ROUND(AVG(delay_days), 1) AS avg_delay_days
FROM delay_events
GROUP BY delay_reason
ORDER BY occurrences DESC;

-- Q037: Weather-attributable delay rate
-- Business question: How much of our delay problem is genuinely weather-driven vs operational?
SELECT
    wd.severity_flag AS origin_weather_severe,
    COUNT(*) AS shipments,
    ROUND(100.0 * AVG(CASE WHEN sp.on_time_flag THEN 0 ELSE 1 END), 2) AS delay_rate_pct
FROM vw_shipment_performance sp
JOIN weather_daily wd ON wd.region_id = sp.origin_region_id AND wd.date = sp.ship_date
WHERE sp.delivery_status IS NOT NULL
GROUP BY wd.severity_flag;

-- Q038: Top 15 highest-cost shipping lanes (origin warehouse -> destination region)
-- Business question: Where should we prioritize route/carrier renegotiation?
SELECT
    w.warehouse_name AS origin_warehouse,
    r.region_name AS destination_region,
    COUNT(*) AS shipment_count,
    ROUND(AVG(sp.total_cost_usd), 2) AS avg_cost_usd
FROM vw_shipment_performance sp
JOIN warehouses w ON w.warehouse_id = sp.warehouse_id
JOIN orders o ON o.order_id = sp.order_id
JOIN customers cu ON cu.customer_id = o.customer_id
JOIN regions r ON r.region_id = cu.region_id
GROUP BY origin_warehouse, destination_region
HAVING COUNT(*) >= 20
ORDER BY avg_cost_usd DESC
LIMIT 15;

-- Q039: Fuel price impact on freight cost trend
-- Business question: How much of our freight cost volatility tracks fuel price movement?
SELECT
    SUBSTR(CAST(fp.date AS VARCHAR), 1, 7) AS month,
    ROUND(AVG(fp.fuel_price_usd_per_liter), 3) AS avg_fuel_price,
    ROUND(AVG(sp.fuel_cost_usd), 2) AS avg_shipment_fuel_cost
FROM vw_shipment_performance sp
JOIN orders o ON o.order_id = sp.order_id
JOIN customers cu ON cu.customer_id = o.customer_id
JOIN regions r ON r.region_id = cu.region_id
JOIN fuel_prices_daily fp ON fp.country_id = r.country_id AND fp.date = sp.ship_date
GROUP BY month
ORDER BY month;

-- Q040: Long-haul vs short-haul delay comparison
-- Business question: Does distance meaningfully predict delay risk?
SELECT
    CASE WHEN distance_km < 500 THEN 'Short-haul (<500km)'
         WHEN distance_km < 3000 THEN 'Medium-haul (500-3000km)'
         ELSE 'Long-haul (3000km+)' END AS haul_type,
    COUNT(*) AS shipments,
    ROUND(100.0 * AVG(CASE WHEN on_time_flag THEN 0 ELSE 1 END), 2) AS delay_rate_pct,
    ROUND(AVG(total_cost_usd), 2) AS avg_cost_usd
FROM vw_shipment_performance
WHERE delivery_status IS NOT NULL
GROUP BY haul_type
ORDER BY delay_rate_pct DESC;
