"""Stage 3b: customer orders, order items, inventory transactions."""
import numpy as np
import pandas as pd
import pickle, os
from datetime import date, timedelta

SEED = 42
rng = np.random.default_rng(SEED + 4)
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

with open(os.path.join(OUT_DIR, "_stage1_cache.pkl"), "rb") as f:
    C = pickle.load(f)
customers, products, warehouses = C["customers"], C["products"], C["warehouses"]
regions, holiday_calendar = C["regions"], C["holiday_calendar"]
countries = C["countries"]

START_DATE = date(2023, 1, 1)
END_DATE = date(2025, 12, 31)

def save(df, name):
    path = os.path.join(OUT_DIR, f"{name}.csv")
    df.to_csv(path, index=False)
    print(f"  {name:<28} {len(df):>9,} rows  -> {path}")

def rand_dates_weighted(n):
    """Order dates with Nov/Dec seasonal + weekday skew via rejection-free weighting."""
    span = (END_DATE - START_DATE).days
    all_days = np.arange(span + 1)
    dts = pd.to_datetime(START_DATE) + pd.to_timedelta(all_days, unit="D")
    weight = np.ones(len(dts))
    weight[dts.month.isin([11, 12])] *= 1.6
    weight[dts.dayofweek.isin([5, 6])] *= 0.7  # slightly fewer weekend B2B-heavy orders
    weight /= weight.sum()
    chosen = rng.choice(all_days, size=n, p=weight)
    return [START_DATE + timedelta(days=int(o)) for o in chosen]

# ----------------------------------------------------------------------
# ORDERS
# ----------------------------------------------------------------------
N_ORDERS = 150_000
cust_sample = customers.sample(n=N_ORDERS, replace=True, random_state=SEED).reset_index(drop=True)
order_dates = rand_dates_weighted(N_ORDERS)

# map customer's region -> a warehouse in same region_group country cluster (simplify: random warehouse
# weighted toward same region if available, else nearest by random assignment)
cust_region = cust_sample["region_id"].values
wh_by_region = warehouses.groupby("region_id")["warehouse_id"].apply(list).to_dict()
fulfilling_wh = []
for reg in cust_region:
    if reg in wh_by_region:
        fulfilling_wh.append(rng.choice(wh_by_region[reg]))
    else:
        fulfilling_wh.append(rng.choice(warehouses["warehouse_id"].values))

status_roll = rng.random(N_ORDERS)
order_status = np.where(status_roll < 0.90, "Delivered",
                 np.where(status_roll < 0.95, "In Transit",
                 np.where(status_roll < 0.98, "Processing", "Cancelled")))

orders = pd.DataFrame({
    "order_id": range(1, N_ORDERS + 1),
    "customer_id": cust_sample["customer_id"].values,
    "warehouse_id": fulfilling_wh,
    "order_date": order_dates,
    "order_status": order_status,
    "segment": cust_sample["segment"].values,
})
save(orders, "orders")

# ----------------------------------------------------------------------
# ORDER ITEMS  (ABC-weighted product selection: A-class ordered far more)
# ----------------------------------------------------------------------
class_weight = products["abc_class"].map({"A": 6.0, "B": 2.5, "C": 1.0}).values
class_weight = class_weight / class_weight.sum()

n_items_per_order = rng.integers(1, 5, N_ORDERS)
order_id_rep = np.repeat(orders["order_id"].values, n_items_per_order)
n_total = len(order_id_rep)

item_prod_idx = rng.choice(len(products), size=n_total, p=class_weight)
item_products = products.iloc[item_prod_idx].reset_index(drop=True)
qty = rng.integers(1, 20, n_total)
unit_price = item_products["unit_price"].values * rng.uniform(0.95, 1.1, n_total)

order_items = pd.DataFrame({
    "order_item_id": range(1, n_total + 1),
    "order_id": order_id_rep,
    "product_id": item_products["product_id"].values,
    "quantity": qty,
    "unit_price": np.round(unit_price, 2),
    "line_total": np.round(qty * unit_price, 2),
})
save(order_items, "order_items")

# ----------------------------------------------------------------------
# INVENTORY TRANSACTIONS (mix of PO receipts / order shipments / adjustments)
# ----------------------------------------------------------------------
N_TXN = 200_000
txn_type = rng.choice(["Receipt", "Shipment", "Adjustment", "Return", "Cycle Count"],
                       size=N_TXN, p=[0.28, 0.45, 0.1, 0.09, 0.08])
txn_wh = rng.choice(warehouses["warehouse_id"], size=N_TXN)
txn_prod_idx = rng.choice(len(products), size=N_TXN, p=class_weight)
txn_products = products.iloc[txn_prod_idx].reset_index(drop=True)
qty_sign = np.where(np.isin(txn_type, ["Receipt", "Return"]), 1, -1)
qty_sign = np.where(txn_type == "Adjustment", rng.choice([-1, 1], N_TXN), qty_sign)
qty_sign = np.where(txn_type == "Cycle Count", 0, qty_sign)
base_qty = rng.integers(1, 500, N_TXN)

def rand_dates(n, start=START_DATE, end=END_DATE):
    span = (end - start).days
    return [start + timedelta(days=int(o)) for o in rng.integers(0, span + 1, size=n)]

inventory_transactions = pd.DataFrame({
    "transaction_id": range(1, N_TXN + 1),
    "warehouse_id": txn_wh,
    "product_id": txn_products["product_id"].values,
    "transaction_type": txn_type,
    "quantity_change": qty_sign * base_qty,
    "transaction_date": rand_dates(N_TXN),
})
save(inventory_transactions, "inventory_transactions")

print("\nStage 3b complete.")
