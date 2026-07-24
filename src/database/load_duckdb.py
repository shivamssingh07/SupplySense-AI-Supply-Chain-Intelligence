"""
DuckDB Loader
=============
Loads the 28 EXISTING raw CSV tables (data/raw/*.csv — not regenerated) into a
DuckDB database file, then builds a set of reusable analytics views on top.

DuckDB was chosen because it is embedded (no server process), reads CSV
natively at speed, and supports full SQL (window functions, CTEs) needed for
the query library in sql/queries/.
"""
from __future__ import annotations
from pathlib import Path

import duckdb

from src.config.settings import RAW_DATA_DIR, ALL_TABLES, DB_PATH, PRIMARY_KEYS
from src.utils.logger import get_logger

log = get_logger("database.load_duckdb")


def build_database(overwrite: bool = True) -> duckdb.DuckDBPyConnection:
    if overwrite and Path(DB_PATH).exists():
        Path(DB_PATH).unlink()
        log.info("Removed existing database at %s for a clean rebuild", DB_PATH)

    con = duckdb.connect(str(DB_PATH))
    log.info("Connected to DuckDB at %s", DB_PATH)

    for table in ALL_TABLES:
        csv_path = Path(RAW_DATA_DIR) / f"{table}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"Existing raw table missing, cannot load: {csv_path}")
        con.execute(f"""
            CREATE OR REPLACE TABLE {table} AS
            SELECT * FROM read_csv_auto('{csv_path.as_posix()}', header=True, sample_size=-1)
        """)
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        log.info(f"Loaded {table:<26} {n:>9,} rows")

    _create_indexes(con)
    _create_analytics_views(con)

    con.commit()
    log.info("Database build complete: %s", DB_PATH)
    return con


def _create_indexes(con: duckdb.DuckDBPyConnection) -> None:
    log.info("Creating indexes on primary/foreign key columns")
    for table, pk in PRIMARY_KEYS.items():
        if pk:
            try:
                con.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_{pk} ON {table}({pk})")
            except Exception as e:  # pragma: no cover
                log.warning(f"Could not index {table}.{pk}: {e}")


def _create_analytics_views(con: duckdb.DuckDBPyConnection) -> None:
    """Reusable denormalized views the SQL query library and ML feature layer
    build on top of, instead of re-joining base tables in every query."""
    log.info("Creating analytics views")

    con.execute("""
        CREATE OR REPLACE VIEW vw_shipment_performance AS
        SELECT
            s.shipment_id, s.order_id, s.warehouse_id, s.carrier_id, s.vehicle_id,
            s.ship_date, s.expected_delivery_date, s.distance_km, s.shipment_status,
            d.actual_delivery_date, d.on_time_flag, d.delivery_status,
            lc.fuel_cost_usd, lc.labor_cost_usd, lc.handling_cost_usd, lc.total_cost_usd,
            de.delay_days, de.delay_reason,
            c.carrier_name, c.mode AS carrier_mode, c.on_time_rate AS carrier_historical_on_time_rate,
            w.warehouse_name, w.region_id AS origin_region_id
        FROM shipments s
        LEFT JOIN deliveries d       ON d.shipment_id = s.shipment_id
        LEFT JOIN logistics_costs lc ON lc.shipment_id = s.shipment_id
        LEFT JOIN delay_events de    ON de.shipment_id = s.shipment_id
        LEFT JOIN carriers c         ON c.carrier_id = s.carrier_id
        LEFT JOIN warehouses w       ON w.warehouse_id = s.warehouse_id
    """)

    con.execute("""
        CREATE OR REPLACE VIEW vw_order_revenue AS
        SELECT
            o.order_id, o.customer_id, o.warehouse_id, o.order_date, o.order_status, o.segment,
            oi.order_item_id, oi.product_id, oi.quantity, oi.unit_price, oi.line_total,
            p.category, p.abc_class, p.unit_cost,
            (oi.unit_price - p.unit_cost) * oi.quantity AS gross_margin
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.order_id
        JOIN products p     ON p.product_id = oi.product_id
    """)

    con.execute("""
        CREATE OR REPLACE VIEW vw_supplier_performance AS
        WITH po_agg AS (
            SELECT
                supplier_id,
                COUNT(*)                                            AS total_pos,
                SUM(CASE WHEN status = 'Fulfilled' THEN 1 ELSE 0 END) AS pos_fulfilled,
                SUM(CASE WHEN status = 'Delayed'   THEN 1 ELSE 0 END) AS pos_delayed,
                SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) AS pos_cancelled
            FROM purchase_orders
            GROUP BY supplier_id
        ),
        risk_agg AS (
            SELECT
                supplier_id,
                COUNT(*)                          AS risk_event_count,
                SUM(financial_impact_usd)         AS total_risk_financial_impact
            FROM risk_events
            GROUP BY supplier_id
        )
        SELECT
            s.supplier_id, s.supplier_name, s.country_id, s.category, s.risk_tier,
            s.reliability_score, s.avg_lead_time_days,
            COALESCE(po.total_pos, 0)       AS total_pos,
            COALESCE(po.pos_fulfilled, 0)   AS pos_fulfilled,
            COALESCE(po.pos_delayed, 0)     AS pos_delayed,
            COALESCE(po.pos_cancelled, 0)   AS pos_cancelled,
            ROUND(100.0 * COALESCE(po.pos_delayed, 0) / NULLIF(po.total_pos, 0), 2) AS delay_rate_pct,
            COALESCE(r.risk_event_count, 0) AS risk_event_count,
            COALESCE(r.total_risk_financial_impact, 0) AS total_risk_financial_impact
        FROM suppliers s
        LEFT JOIN po_agg po   ON po.supplier_id = s.supplier_id
        LEFT JOIN risk_agg r  ON r.supplier_id = s.supplier_id
    """)

    con.execute("""
        CREATE OR REPLACE VIEW vw_inventory_health AS
        SELECT
            i.inventory_id, i.warehouse_id, i.product_id,
            i.on_hand_units, i.safety_stock_units, i.reorder_point_units, i.avg_daily_demand,
            p.category, p.abc_class, p.unit_cost, p.unit_price,
            w.warehouse_name, w.capacity_units,
            ROUND(i.on_hand_units / NULLIF(i.avg_daily_demand, 0), 1)   AS days_of_supply,
            CASE WHEN i.on_hand_units <= i.safety_stock_units THEN 1 ELSE 0 END AS below_safety_stock_flag,
            CASE WHEN i.on_hand_units <= i.reorder_point_units THEN 1 ELSE 0 END AS reorder_flag,
            i.on_hand_units * p.unit_cost                              AS inventory_value_usd
        FROM inventory i
        JOIN products p    ON p.product_id = i.product_id
        JOIN warehouses w  ON w.warehouse_id = i.warehouse_id
    """)

    con.execute("""
        CREATE OR REPLACE VIEW vw_product_abc_xyz AS
        WITH revenue AS (
            SELECT product_id, SUM(line_total) AS total_revenue, COUNT(DISTINCT order_id) AS order_count
            FROM order_items
            GROUP BY product_id
        ),
        ranked AS (
            SELECT product_id, total_revenue, order_count,
                   SUM(total_revenue) OVER (ORDER BY total_revenue DESC)
                     / SUM(total_revenue) OVER () AS cum_revenue_pct
            FROM revenue
        ),
        variability AS (
            SELECT product_id,
                   STDDEV(demand_units) / NULLIF(AVG(demand_units), 0) AS cv
            FROM demand_history
            GROUP BY product_id
        ),
        variability_ranked AS (
            -- Quantile-based (not fixed CV cutoffs): fixed industry thresholds of
            -- 0.5/1.0 don't discriminate well on this dataset's actual variability
            -- distribution (nearly everything falls under 0.5), so XYZ is assigned
            -- by CV tercile instead — consistent with how ABC is assigned by revenue
            -- percentile rather than an absolute dollar cutoff.
            SELECT product_id, cv,
                   NTILE(3) OVER (ORDER BY cv ASC) AS cv_tercile
            FROM variability
        )
        SELECT
            r.product_id, r.total_revenue, r.order_count, r.cum_revenue_pct,
            CASE WHEN r.cum_revenue_pct <= 0.70 THEN 'A'
                 WHEN r.cum_revenue_pct <= 0.90 THEN 'B'
                 ELSE 'C' END AS abc_class,
            v.cv AS demand_coefficient_of_variation,
            CASE WHEN v.cv_tercile = 1 THEN 'X'
                 WHEN v.cv_tercile = 2 THEN 'Y'
                 ELSE 'Z' END AS xyz_class
        FROM ranked r
        LEFT JOIN variability_ranked v ON v.product_id = r.product_id
    """)

    log.info("Analytics views created: vw_shipment_performance, vw_order_revenue, "
             "vw_supplier_performance, vw_inventory_health, vw_product_abc_xyz")


if __name__ == "__main__":
    conn = build_database(overwrite=True)
    tables = conn.execute("SHOW TABLES").fetchall()
    log.info("Database now contains %d objects (tables + views)", len(tables))
    conn.close()
