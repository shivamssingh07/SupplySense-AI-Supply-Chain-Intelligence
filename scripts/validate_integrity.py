"""Referential integrity checks across all generated tables."""
import pandas as pd
import os

DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

def load(name):
    return pd.read_csv(os.path.join(DIR, f"{name}.csv"))

checks = [
    ("regions.country_id", "regions", "country_id", "countries", "country_id"),
    ("warehouses.region_id", "warehouses", "region_id", "regions", "region_id"),
    ("suppliers.country_id", "suppliers", "country_id", "countries", "country_id"),
    ("customers.region_id", "customers", "region_id", "regions", "region_id"),
    ("employees.warehouse_id", "employees", "warehouse_id", "warehouses", "warehouse_id"),
    ("vehicles.carrier_id", "vehicles", "carrier_id", "carriers", "carrier_id"),
    ("supplier_contracts.supplier_id", "supplier_contracts", "supplier_id", "suppliers", "supplier_id"),
    ("purchase_orders.supplier_id", "purchase_orders", "supplier_id", "suppliers", "supplier_id"),
    ("purchase_orders.warehouse_id", "purchase_orders", "warehouse_id", "warehouses", "warehouse_id"),
    ("purchase_order_items.po_id", "purchase_order_items", "po_id", "purchase_orders", "po_id"),
    ("purchase_order_items.product_id", "purchase_order_items", "product_id", "products", "product_id"),
    ("inventory.warehouse_id", "inventory", "warehouse_id", "warehouses", "warehouse_id"),
    ("inventory.product_id", "inventory", "product_id", "products", "product_id"),
    ("inventory_transactions.warehouse_id", "inventory_transactions", "warehouse_id", "warehouses", "warehouse_id"),
    ("inventory_transactions.product_id", "inventory_transactions", "product_id", "products", "product_id"),
    ("orders.customer_id", "orders", "customer_id", "customers", "customer_id"),
    ("orders.warehouse_id", "orders", "warehouse_id", "warehouses", "warehouse_id"),
    ("order_items.order_id", "order_items", "order_id", "orders", "order_id"),
    ("order_items.product_id", "order_items", "product_id", "products", "product_id"),
    ("shipments.order_id", "shipments", "order_id", "orders", "order_id"),
    ("shipments.warehouse_id", "shipments", "warehouse_id", "warehouses", "warehouse_id"),
    ("shipments.carrier_id", "shipments", "carrier_id", "carriers", "carrier_id"),
    ("shipments.vehicle_id", "shipments", "vehicle_id", "vehicles", "vehicle_id"),
    ("deliveries.shipment_id", "deliveries", "shipment_id", "shipments", "shipment_id"),
    ("delay_events.shipment_id", "delay_events", "shipment_id", "shipments", "shipment_id"),
    ("logistics_costs.shipment_id", "logistics_costs", "shipment_id", "shipments", "shipment_id"),
    ("gps_tracking.shipment_id", "gps_tracking", "shipment_id", "shipments", "shipment_id"),
    ("warehouse_sensors.warehouse_id", "warehouse_sensors", "warehouse_id", "warehouses", "warehouse_id"),
    ("returns.order_item_id", "returns", "order_item_id", "order_items", "order_item_id"),
    ("risk_events.supplier_id", "risk_events", "supplier_id", "suppliers", "supplier_id"),
    ("holiday_calendar.country_id", "holiday_calendar", "country_id", "countries", "country_id"),
    ("weather_daily.region_id", "weather_daily", "region_id", "regions", "region_id"),
    ("fuel_prices_daily.country_id", "fuel_prices_daily", "country_id", "countries", "country_id"),
    ("demand_history.product_id", "demand_history", "product_id", "products", "product_id"),
    ("demand_history.region_id", "demand_history", "region_id", "regions", "region_id"),
]

print(f"{'Check':<42}{'Orphans':>10}{'Status':>10}")
print("-" * 62)
all_ok = True
for label, child_tbl, child_col, parent_tbl, parent_col in checks:
    child = load(child_tbl)
    parent = load(parent_tbl)
    orphans = (~child[child_col].isin(parent[parent_col])).sum()
    status = "OK" if orphans == 0 else "FAIL"
    if orphans != 0:
        all_ok = False
    print(f"{label:<42}{orphans:>10}{status:>10}")

print("-" * 62)
print("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED — review above")
