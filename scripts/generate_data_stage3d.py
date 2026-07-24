"""Stage 3d: warehouse sensors, returns, supplier risk events."""
import numpy as np
import pandas as pd
import pickle, os
from datetime import date, timedelta

SEED = 42
rng = np.random.default_rng(SEED + 6)
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

with open(os.path.join(OUT_DIR, "_stage1_cache.pkl"), "rb") as f:
    C = pickle.load(f)
warehouses, suppliers = C["warehouses"], C["suppliers"]

order_items = pd.read_csv(os.path.join(OUT_DIR, "order_items.csv"))
orders = pd.read_csv(os.path.join(OUT_DIR, "orders.csv"), parse_dates=["order_date"])

START_DATE = date(2023, 1, 1)
END_DATE = date(2025, 12, 31)

def save(df, name):
    path = os.path.join(OUT_DIR, f"{name}.csv")
    df.to_csv(path, index=False)
    print(f"  {name:<28} {len(df):>9,} rows  -> {path}")

def rand_dates(n, start=START_DATE, end=END_DATE):
    span = (end - start).days
    return [start + timedelta(days=int(o)) for o in rng.integers(0, span + 1, size=n)]

# ----------------------------------------------------------------------
# WAREHOUSE SENSORS  (a handful of readings/day for a sample of warehouses,
# skewed toward Cold Storage which needs constant monitoring)
# ----------------------------------------------------------------------
rows = []
sid = 1
for _, w in warehouses.iterrows():
    reads_per_day = 3 if w["warehouse_type"] == "Cold Storage" else 1
    n_days_sampled = 300 if w["warehouse_type"] == "Cold Storage" else 90
    sample_dates = rand_dates(n_days_sampled)
    base_temp = 4.0 if w["warehouse_type"] == "Cold Storage" else 21.0
    for d in sample_dates:
        for _ in range(reads_per_day):
            temp = base_temp + rng.normal(0, 1.5)
            humidity = np.clip(rng.normal(45, 8), 15, 90)
            alert = abs(temp - base_temp) > 4
            rows.append({
                "sensor_reading_id": sid, "warehouse_id": w["warehouse_id"],
                "reading_date": d, "temperature_c": round(float(temp), 1),
                "humidity_pct": round(float(humidity), 1), "alert_flag": bool(alert),
            })
            sid += 1
warehouse_sensors = pd.DataFrame(rows)
save(warehouse_sensors, "warehouse_sensors")

# ----------------------------------------------------------------------
# RETURNS  (sample of order_items)
# ----------------------------------------------------------------------
N_RETURNS = 12_000
ret_items = order_items.sample(n=N_RETURNS, random_state=SEED).reset_index(drop=True)
ret_order_dates = orders.set_index("order_id").loc[ret_items["order_id"], "order_date"].values
return_lag = rng.integers(2, 30, N_RETURNS)
return_date = pd.to_datetime(ret_order_dates) + pd.to_timedelta(return_lag, unit="D")

RETURN_REASONS = ["Defective Product", "Wrong Item Shipped", "Customer Changed Mind",
                   "Damaged in Transit", "Late Delivery", "Not as Described"]
returns = pd.DataFrame({
    "return_id": range(1, N_RETURNS + 1),
    "order_item_id": ret_items["order_item_id"].values,
    "return_date": return_date,
    "return_reason": rng.choice(RETURN_REASONS, size=N_RETURNS, p=[0.22, 0.15, 0.25, 0.18, 0.1, 0.1]),
    "refund_amount": np.round(ret_items["line_total"].values * rng.uniform(0.85, 1.0, N_RETURNS), 2),
})
save(returns, "returns")

# ----------------------------------------------------------------------
# RISK EVENTS  (skewed toward High/Medium risk-tier suppliers)
# ----------------------------------------------------------------------
N_RISK = 4_500
tier_weight = suppliers["risk_tier"].map({"Low": 1.0, "Medium": 3.0, "High": 7.0}).values
tier_weight = tier_weight / tier_weight.sum()
risk_supplier_idx = rng.choice(len(suppliers), size=N_RISK, p=tier_weight)
risk_supplier = suppliers.iloc[risk_supplier_idx].reset_index(drop=True)

RISK_TYPES = ["Late Shipment", "Quality Failure", "Financial Instability",
              "Compliance Violation", "Capacity Shortage", "Geopolitical Disruption",
              "Contract Breach"]
severity = rng.choice(["Low", "Medium", "High", "Critical"], size=N_RISK, p=[0.4, 0.35, 0.18, 0.07])

risk_events = pd.DataFrame({
    "risk_event_id": range(1, N_RISK + 1),
    "supplier_id": risk_supplier["supplier_id"].values,
    "event_date": rand_dates(N_RISK),
    "risk_type": rng.choice(RISK_TYPES, size=N_RISK),
    "severity": severity,
    "financial_impact_usd": np.round(np.where(
        np.isin(severity, ["High", "Critical"]),
        rng.uniform(20_000, 500_000, N_RISK),
        rng.uniform(500, 20_000, N_RISK)), 2),
})
save(risk_events, "risk_events")

print("\nStage 3d complete. All tables generated.")

# cleanup cache
cache_path = os.path.join(OUT_DIR, "_stage1_cache.pkl")
if os.path.exists(cache_path):
    os.remove(cache_path)
