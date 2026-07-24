"""
Feature Engineering
====================
Builds ML-ready feature tables from the DuckDB warehouse and writes them back
as new tables (prefixed feat_) so model training code (src/models/) never has
to re-derive features from raw joins. All rolling/lag features are computed
strictly from data available as of the row's own date — no forward-looking
leakage.
"""
from __future__ import annotations
import duckdb

from src.config.settings import DB_PATH
from src.utils.logger import get_logger

log = get_logger("features.build_features")


def _connect():
    return duckdb.connect(str(DB_PATH))


# ---------------------------------------------------------------------------
# 1. Demand forecasting features (product x region x month)
# ---------------------------------------------------------------------------
def build_demand_features(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE OR REPLACE TABLE feat_demand AS
        WITH base AS (
            SELECT
                dh.product_id, dh.region_id, dh.month, dh.demand_units,
                p.category, p.abc_class, p.unit_price,
                CAST(SUBSTR(dh.month, 1, 4) AS INT) AS yr,
                CAST(SUBSTR(dh.month, 6, 2) AS INT) AS mo
            FROM demand_history dh
            JOIN products p ON p.product_id = dh.product_id
        ),
        with_lags AS (
            SELECT *,
                LAG(demand_units, 1) OVER (PARTITION BY product_id, region_id ORDER BY month) AS demand_lag_1,
                LAG(demand_units, 3) OVER (PARTITION BY product_id, region_id ORDER BY month) AS demand_lag_3,
                LAG(demand_units, 12) OVER (PARTITION BY product_id, region_id ORDER BY month) AS demand_lag_12,
                AVG(demand_units) OVER (
                    PARTITION BY product_id, region_id ORDER BY month
                    ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING
                ) AS rolling_avg_3mo,
                AVG(demand_units) OVER (
                    PARTITION BY product_id, region_id ORDER BY month
                    ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING
                ) AS rolling_avg_6mo,
                STDDEV(demand_units) OVER (
                    PARTITION BY product_id, region_id ORDER BY month
                    ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING
                ) AS rolling_std_6mo,
                CASE WHEN mo IN (11, 12) THEN 1 ELSE 0 END AS is_holiday_season
            FROM base
        )
        SELECT * FROM with_lags
        WHERE demand_lag_1 IS NOT NULL  -- drop rows with no history to lag from
    """)
    n = con.execute("SELECT COUNT(*) FROM feat_demand").fetchone()[0]
    log.info("feat_demand built: %d rows", n)


# ---------------------------------------------------------------------------
# 2. Supplier risk features (one row per supplier, current snapshot)
# ---------------------------------------------------------------------------
def build_supplier_features(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE OR REPLACE TABLE feat_supplier AS
        WITH base AS (
            SELECT
                s.supplier_id, s.risk_tier, s.reliability_score, s.avg_lead_time_days,
                s.category,
                DATE_DIFF('day', s.onboarded_date, CURRENT_DATE) AS days_since_onboarded,
                vp.total_pos, vp.pos_fulfilled, vp.pos_delayed, vp.pos_cancelled,
                vp.delay_rate_pct, vp.risk_event_count, vp.total_risk_financial_impact,
                COALESCE(sc.contract_count, 0) AS active_contract_count,
                COALESCE(sc.avg_sla, 0) AS avg_contracted_sla_pct
            FROM suppliers s
            JOIN vw_supplier_performance vp ON vp.supplier_id = s.supplier_id
            LEFT JOIN (
                SELECT supplier_id, COUNT(*) AS contract_count, AVG(sla_on_time_pct) AS avg_sla
                FROM supplier_contracts GROUP BY supplier_id
            ) sc ON sc.supplier_id = s.supplier_id
        )
        -- Label defined by quantile (top quartile on delay rate OR financial impact),
        -- not fixed absolute cutoffs — fixed thresholds (e.g. "risk_event_count > 5")
        -- labeled 100% of suppliers "high risk" against this dataset's actual scale,
        -- which is a useless target. Quantile-based labeling guarantees the label
        -- actually discriminates, mirroring the ABC/XYZ fix applied in the SQL layer.
        SELECT *,
            CASE WHEN delay_rate_pct >= (SELECT QUANTILE_CONT(delay_rate_pct, 0.75) FROM base)
                   OR total_risk_financial_impact >= (SELECT QUANTILE_CONT(total_risk_financial_impact, 0.75) FROM base)
                 THEN 1 ELSE 0 END AS is_high_risk_label
        FROM base
    """)
    n = con.execute("SELECT COUNT(*) FROM feat_supplier").fetchone()[0]
    log.info("feat_supplier built: %d rows", n)


# ---------------------------------------------------------------------------
# 3. Shipment delay-prediction features (one row per shipment)
# ---------------------------------------------------------------------------
def build_shipment_features(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE OR REPLACE TABLE feat_shipment AS
        SELECT
            sp.shipment_id, sp.ship_date, sp.distance_km, sp.carrier_mode,
            sp.carrier_historical_on_time_rate,
            DAYOFWEEK(sp.ship_date) AS ship_day_of_week,
            MONTH(sp.ship_date) AS ship_month,
            CASE WHEN MONTH(sp.ship_date) IN (11, 12) THEN 1 ELSE 0 END AS is_holiday_season,
            COALESCE(wd.severity_flag, FALSE) AS origin_weather_severe,
            wd.temperature_c AS origin_temperature_c,
            fp.fuel_price_usd_per_liter,
            sp.origin_region_id,
            -- label
            CASE WHEN sp.on_time_flag = FALSE THEN 1 ELSE 0 END AS is_delayed_label
        FROM vw_shipment_performance sp
        LEFT JOIN weather_daily wd ON wd.region_id = sp.origin_region_id AND wd.date = sp.ship_date
        LEFT JOIN warehouses w ON w.warehouse_id = sp.warehouse_id
        LEFT JOIN regions r ON r.region_id = w.region_id
        LEFT JOIN fuel_prices_daily fp ON fp.country_id = r.country_id AND fp.date = sp.ship_date
        WHERE sp.delivery_status IS NOT NULL  -- only completed deliveries have a known label
    """)
    n = con.execute("SELECT COUNT(*) FROM feat_shipment").fetchone()[0]
    log.info("feat_shipment built: %d rows", n)


# ---------------------------------------------------------------------------
# 4. Inventory / stockout-risk features (one row per warehouse x product)
# ---------------------------------------------------------------------------
def build_inventory_features(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE OR REPLACE TABLE feat_inventory AS
        SELECT
            ih.warehouse_id, ih.product_id, ih.category, ih.abc_class,
            ih.on_hand_units, ih.safety_stock_units, ih.reorder_point_units,
            ih.avg_daily_demand, ih.days_of_supply, ih.inventory_value_usd,
            axz.xyz_class,
            axz.demand_coefficient_of_variation,
            -- label: already at/below safety stock right now (stockout risk realized)
            ih.below_safety_stock_flag AS is_stockout_risk_label
        FROM vw_inventory_health ih
        LEFT JOIN vw_product_abc_xyz axz ON axz.product_id = ih.product_id
    """)
    n = con.execute("SELECT COUNT(*) FROM feat_inventory").fetchone()[0]
    log.info("feat_inventory built: %d rows", n)


def build_all_features() -> None:
    con = _connect()
    log.info("Building feature tables from DuckDB warehouse")
    build_demand_features(con)
    build_supplier_features(con)
    build_shipment_features(con)
    build_inventory_features(con)
    con.commit()
    con.close()
    log.info("All feature tables built successfully")


if __name__ == "__main__":
    build_all_features()
