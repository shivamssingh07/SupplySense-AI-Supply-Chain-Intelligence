-- =============================================================================
-- CATEGORY: SUPPLIER ANALYTICS
-- =============================================================================

-- Q017: Full supplier scorecard
-- Business question: How does every supplier perform across PO fulfillment and risk?
SELECT
    supplier_name, risk_tier, reliability_score, avg_lead_time_days,
    total_pos, pos_fulfilled, pos_delayed, pos_cancelled, delay_rate_pct,
    risk_event_count, total_risk_financial_impact
FROM vw_supplier_performance
ORDER BY delay_rate_pct DESC;

-- Q018: Top 10 highest-risk suppliers by financial impact
-- Business question: Which suppliers should procurement re-evaluate first?
SELECT supplier_name, risk_tier, risk_event_count, total_risk_financial_impact, delay_rate_pct
FROM vw_supplier_performance
ORDER BY total_risk_financial_impact DESC
LIMIT 10;

-- Q019: Supplier SLA compliance vs contracted SLA
-- Business question: Which suppliers are missing their contractual SLA commitments?
SELECT
    s.supplier_name, sc.sla_on_time_pct AS contracted_sla_pct,
    vp.delay_rate_pct AS actual_delay_rate_pct,
    (100 - vp.delay_rate_pct) AS actual_on_time_pct,
    ROUND((100 - vp.delay_rate_pct) - sc.sla_on_time_pct, 2) AS sla_gap_pct
FROM supplier_contracts sc
JOIN suppliers s ON s.supplier_id = sc.supplier_id
JOIN vw_supplier_performance vp ON vp.supplier_id = s.supplier_id
WHERE sc.end_date >= CURRENT_DATE OR sc.end_date IS NULL
ORDER BY sla_gap_pct ASC
LIMIT 30;

-- Q020: Average lead time by supplier risk tier
-- Business question: Does risk tier actually correlate with slower fulfillment?
SELECT risk_tier,
       COUNT(*) AS supplier_count,
       ROUND(AVG(avg_lead_time_days), 1) AS avg_lead_time_days,
       ROUND(AVG(reliability_score), 3) AS avg_reliability_score
FROM suppliers
GROUP BY risk_tier
ORDER BY avg_lead_time_days DESC;

-- Q021: Supplier spend concentration (top suppliers by PO line value)
-- Business question: How concentrated is our procurement spend — single-supplier risk exposure?
SELECT
    s.supplier_name,
    ROUND(SUM(poi.line_total), 2) AS total_spend,
    ROUND(100.0 * SUM(poi.line_total) / SUM(SUM(poi.line_total)) OVER (), 2) AS pct_of_total_spend
FROM purchase_order_items poi
JOIN purchase_orders po ON po.po_id = poi.po_id
JOIN suppliers s ON s.supplier_id = po.supplier_id
GROUP BY s.supplier_name
ORDER BY total_spend DESC
LIMIT 20;

-- Q022: Risk event breakdown by type and severity
-- Business question: What kinds of supplier risk are most common, and how severe?
SELECT risk_type, severity, COUNT(*) AS event_count, ROUND(SUM(financial_impact_usd), 2) AS total_impact
FROM risk_events
GROUP BY risk_type, severity
ORDER BY total_impact DESC;

-- Q023: Supplier category performance comparison
-- Business question: Which supplier categories (Electronics, Packaging, etc.) are riskiest?
SELECT
    category,
    COUNT(*) AS supplier_count,
    ROUND(AVG(reliability_score), 3) AS avg_reliability,
    ROUND(AVG(avg_lead_time_days), 1) AS avg_lead_time_days
FROM suppliers
GROUP BY category
ORDER BY avg_reliability ASC;

-- Q024: Contract value at risk (contracts with suppliers in the High risk tier)
-- Business question: What's the total contract value exposed to high-risk suppliers?
SELECT
    s.risk_tier,
    COUNT(sc.contract_id) AS contract_count,
    ROUND(SUM(sc.contract_value_usd), 2) AS total_contract_value_usd
FROM supplier_contracts sc
JOIN suppliers s ON s.supplier_id = sc.supplier_id
GROUP BY s.risk_tier
ORDER BY total_contract_value_usd DESC;
