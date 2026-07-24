"""
Central configuration for SupplySense AI.
All paths, thresholds, and constants used across the pipeline live here so
nothing is hardcoded inside individual modules.
"""
from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
DB_DIR = PROJECT_ROOT / "database"
DB_PATH = DB_DIR / "supplysense.duckdb"
LOG_DIR = PROJECT_ROOT / "logs"
REPORTS_DIR = PROJECT_ROOT / "reports"
MODELS_DIR = PROJECT_ROOT / "models" / "trained"
SQL_QUERIES_DIR = PROJECT_ROOT / "sql" / "queries"

for _d in (DB_DIR, LOG_DIR, REPORTS_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Table registry — every table the ETL layer expects to find in RAW_DATA_DIR,
# grouped by role. Used by the loader, the validator, and the docs generator
# so there is exactly one place that knows the full table list.
# ---------------------------------------------------------------------------
DIMENSION_TABLES = [
    "countries", "regions", "warehouses", "suppliers", "products",
    "customers", "employees", "carriers", "vehicles", "holiday_calendar",
]

TIME_SERIES_TABLES = ["weather_daily", "fuel_prices_daily", "demand_history"]

FACT_TABLES = [
    "supplier_contracts", "purchase_orders", "purchase_order_items",
    "inventory", "inventory_transactions", "orders", "order_items",
    "shipments", "deliveries", "delay_events", "logistics_costs",
    "gps_tracking", "warehouse_sensors", "returns", "risk_events",
]

ALL_TABLES = DIMENSION_TABLES + TIME_SERIES_TABLES + FACT_TABLES

# Primary key column per table (used by the loader for indexing + dedup checks)
PRIMARY_KEYS = {
    "countries": "country_id", "regions": "region_id", "warehouses": "warehouse_id",
    "suppliers": "supplier_id", "products": "product_id", "customers": "customer_id",
    "employees": "employee_id", "carriers": "carrier_id", "vehicles": "vehicle_id",
    "holiday_calendar": None,  # composite, no single PK
    "weather_daily": None, "fuel_prices_daily": None, "demand_history": None,
    "supplier_contracts": "contract_id", "purchase_orders": "po_id",
    "purchase_order_items": "po_item_id", "inventory": "inventory_id",
    "inventory_transactions": "transaction_id", "orders": "order_id",
    "order_items": "order_item_id", "shipments": "shipment_id",
    "deliveries": "delivery_id", "delay_events": "delay_event_id",
    "logistics_costs": None,  # 1:1 keyed on shipment_id but no surrogate id column
    "gps_tracking": "ping_id", "warehouse_sensors": "sensor_reading_id",
    "returns": "return_id", "risk_events": "risk_event_id",
}

# Foreign key relationships: (child_table, child_col) -> (parent_table, parent_col)
FOREIGN_KEYS = [
    ("regions", "country_id", "countries", "country_id"),
    ("warehouses", "region_id", "regions", "region_id"),
    ("suppliers", "country_id", "countries", "country_id"),
    ("customers", "region_id", "regions", "region_id"),
    ("employees", "warehouse_id", "warehouses", "warehouse_id"),
    ("vehicles", "carrier_id", "carriers", "carrier_id"),
    ("supplier_contracts", "supplier_id", "suppliers", "supplier_id"),
    ("purchase_orders", "supplier_id", "suppliers", "supplier_id"),
    ("purchase_orders", "warehouse_id", "warehouses", "warehouse_id"),
    ("purchase_order_items", "po_id", "purchase_orders", "po_id"),
    ("purchase_order_items", "product_id", "products", "product_id"),
    ("inventory", "warehouse_id", "warehouses", "warehouse_id"),
    ("inventory", "product_id", "products", "product_id"),
    ("inventory_transactions", "warehouse_id", "warehouses", "warehouse_id"),
    ("inventory_transactions", "product_id", "products", "product_id"),
    ("orders", "customer_id", "customers", "customer_id"),
    ("orders", "warehouse_id", "warehouses", "warehouse_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("shipments", "order_id", "orders", "order_id"),
    ("shipments", "warehouse_id", "warehouses", "warehouse_id"),
    ("shipments", "carrier_id", "carriers", "carrier_id"),
    ("shipments", "vehicle_id", "vehicles", "vehicle_id"),
    ("deliveries", "shipment_id", "shipments", "shipment_id"),
    ("delay_events", "shipment_id", "shipments", "shipment_id"),
    ("logistics_costs", "shipment_id", "shipments", "shipment_id"),
    ("gps_tracking", "shipment_id", "shipments", "shipment_id"),
    ("warehouse_sensors", "warehouse_id", "warehouses", "warehouse_id"),
    ("returns", "order_item_id", "order_items", "order_item_id"),
    ("risk_events", "supplier_id", "suppliers", "supplier_id"),
    ("holiday_calendar", "country_id", "countries", "country_id"),
    ("weather_daily", "region_id", "regions", "region_id"),
    ("fuel_prices_daily", "country_id", "countries", "country_id"),
    ("demand_history", "product_id", "products", "product_id"),
    ("demand_history", "region_id", "regions", "region_id"),
]


# ---------------------------------------------------------------------------
# Business thresholds (used by feature engineering, ML labels, KPI layer)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class BusinessRules:
    stockout_horizon_days: int = 14          # "at risk of stockout in N days"
    late_delivery_threshold_days: int = 1     # >0 days late counts as "delayed"
    high_risk_reliability_cutoff: float = 0.75
    otif_on_time_window_days: int = 0         # 0 = must meet expected date exactly or earlier
    abc_a_cutoff_pct: float = 0.70            # cumulative revenue share for class A
    abc_b_cutoff_pct: float = 0.90            # cumulative revenue share for class B (A+B)
    default_service_level_z: float = 1.65     # ~95% service level for safety stock (EOQ module)
    ordering_cost_usd: float = 75.0           # assumed fixed cost per PO (EOQ module)
    holding_cost_pct_of_unit_cost: float = 0.22  # annual holding cost as % of unit cost


BUSINESS_RULES = BusinessRules()

# Train/test split boundary for all time-aware ML models (documented in §8.3)
TRAIN_TEST_SPLIT_DATE = "2025-01-01"

RANDOM_SEED = 42

LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
