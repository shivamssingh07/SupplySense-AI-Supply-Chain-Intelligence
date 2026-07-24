"""Stage 3a: procurement & inventory tables."""
import numpy as np
import pandas as pd
import pickle, os
from datetime import date, timedelta

SEED = 42
rng = np.random.default_rng(SEED + 3)
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

with open(os.path.join(OUT_DIR, "_stage1_cache.pkl"), "rb") as f:
    C = pickle.load(f)
suppliers, products, warehouses = C["suppliers"], C["products"], C["warehouses"]

START_DATE = date(2023, 1, 1)
END_DATE = date(2025, 12, 31)

def save(df, name):
    path = os.path.join(OUT_DIR, f"{name}.csv")
    df.to_csv(path, index=False)
    print(f"  {name:<28} {len(df):>9,} rows  -> {path}")

def rand_dates(n, start=START_DATE, end=END_DATE):
    span = (end - start).days
    return np.array([start + timedelta(days=int(o)) for o in rng.integers(0, span + 1, size=n)])

# ----------------------------------------------------------------------
# SUPPLIER CONTRACTS
# ----------------------------------------------------------------------
rows = []
cid = 1
for _, s in suppliers.iterrows():
    n_contracts = rng.integers(1, 4)
    for _ in range(n_contracts):
        start = rand_dates(1, date(2019, 1, 1), date(2025, 6, 1))[0]
        duration_days = int(rng.integers(180, 1095))
        rows.append({
            "contract_id": cid, "supplier_id": s["supplier_id"],
            "start_date": start, "end_date": start + timedelta(days=duration_days),
            "contract_value_usd": round(rng.uniform(50_000, 5_000_000), 2),
            "payment_terms": rng.choice(["Net 30", "Net 45", "Net 60", "Net 90"]),
            "sla_on_time_pct": round(float(np.clip(s["reliability_score"] * 100 + rng.normal(0, 3), 50, 99.5)), 1),
        })
        cid += 1
supplier_contracts = pd.DataFrame(rows)
save(supplier_contracts, "supplier_contracts")

# ----------------------------------------------------------------------
# PURCHASE ORDERS + PURCHASE ORDER ITEMS
# ----------------------------------------------------------------------
N_PO = 40_000
po_supplier_idx = rng.integers(0, len(suppliers), N_PO)
po_supplier = suppliers.iloc[po_supplier_idx].reset_index(drop=True)
po_order_dates = rand_dates(N_PO)
lead_times = np.clip(rng.normal(po_supplier["avg_lead_time_days"].values, 2), 1, 90)
expected_delivery = [d + timedelta(days=int(lt)) for d, lt in zip(po_order_dates, lead_times)]

# status depends on reliability: unreliable suppliers -> more "Delayed"/"Cancelled"
u = rng.random(N_PO)
rel = po_supplier["reliability_score"].values
status = np.where(u < rel * 0.85, "Fulfilled",
          np.where(u < rel * 0.85 + (1 - rel) * 0.7, "Delayed", "Cancelled"))

purchase_orders = pd.DataFrame({
    "po_id": range(1, N_PO + 1),
    "supplier_id": po_supplier["supplier_id"].values,
    "warehouse_id": rng.choice(warehouses["warehouse_id"], size=N_PO),
    "order_date": po_order_dates,
    "expected_delivery_date": expected_delivery,
    "status": status,
})
save(purchase_orders, "purchase_orders")

# items: 1-6 lines per PO
n_items_per_po = rng.integers(1, 7, N_PO)
po_id_rep = np.repeat(purchase_orders["po_id"].values, n_items_per_po)
n_total_items = len(po_id_rep)
item_products = products.sample(n=n_total_items, replace=True, random_state=SEED).reset_index(drop=True)
qty = rng.integers(50, 5000, n_total_items)
unit_cost = item_products["unit_cost"].values * rng.uniform(0.9, 1.05, n_total_items)

purchase_order_items = pd.DataFrame({
    "po_item_id": range(1, n_total_items + 1),
    "po_id": po_id_rep,
    "product_id": item_products["product_id"].values,
    "quantity": qty,
    "unit_cost": np.round(unit_cost, 2),
    "line_total": np.round(qty * unit_cost, 2),
})
save(purchase_order_items, "purchase_order_items")

# ----------------------------------------------------------------------
# INVENTORY (warehouse x product snapshot, ~560 SKUs per warehouse)
# ----------------------------------------------------------------------
rows = []
inv_id = 1
for _, w in warehouses.iterrows():
    n_sku = min(560, len(products))
    sample_products = products.sample(n=n_sku, random_state=int(w["warehouse_id"])).reset_index(drop=True)
    for _, p in sample_products.iterrows():
        avg_daily_demand = max(1, p["demand_weight"] * rng.uniform(2, 5))
        safety_stock = int(avg_daily_demand * rng.uniform(5, 12))
        reorder_point = int(safety_stock + avg_daily_demand * rng.uniform(7, 15))
        on_hand = int(max(0, rng.normal(reorder_point * rng.uniform(0.8, 2.2), reorder_point * 0.3)))
        rows.append({
            "inventory_id": inv_id, "warehouse_id": w["warehouse_id"], "product_id": p["product_id"],
            "on_hand_units": on_hand, "safety_stock_units": safety_stock,
            "reorder_point_units": reorder_point,
            "avg_daily_demand": round(avg_daily_demand, 2),
            "last_updated": rand_dates(1, date(2025, 10, 1), END_DATE)[0],
        })
        inv_id += 1
inventory = pd.DataFrame(rows)
save(inventory, "inventory")

print("\nStage 3a complete.")
