"""
SupplySense AI — Synthetic Enterprise Supply Chain Data Generator
====================================================================
Generates 28 relationally-consistent CSV tables simulating a global
mid-to-large enterprise supply chain over 2023-01-01 -> 2025-12-31.

Design principles:
  - Every fact row references real parent keys (no orphans).
  - Distributions are business-informed, not uniform noise (seasonality,
    supplier risk tiers, ABC product classes, weather-driven delays).
  - Fully reproducible via a fixed RNG seed.

Run:  python generate_data.py
Output: ../data/raw/*.csv
"""

import numpy as np
import pandas as pd
from faker import Faker
from datetime import date, timedelta
import os

SEED = 42
rng = np.random.default_rng(SEED)
fake = Faker()
Faker.seed(SEED)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(OUT_DIR, exist_ok=True)

START_DATE = date(2023, 1, 1)
END_DATE = date(2025, 12, 31)
ALL_DATES = pd.date_range(START_DATE, END_DATE, freq="D")
N_DAYS = len(ALL_DATES)

def save(df: pd.DataFrame, name: str):
    path = os.path.join(OUT_DIR, f"{name}.csv")
    df.to_csv(path, index=False)
    print(f"  {name:<28} {len(df):>9,} rows  -> {path}")

def pick_dates(n, start=START_DATE, end=END_DATE):
    span = (end - start).days
    offsets = rng.integers(0, span + 1, size=n)
    return [start + timedelta(days=int(o)) for o in offsets]

print("=" * 70)
print("SupplySense AI — Data Generation")
print("=" * 70)

# ----------------------------------------------------------------------
# 1. COUNTRIES
# ----------------------------------------------------------------------
COUNTRY_DEFS = [
    ("USA", "North America", "USD"), ("Canada", "North America", "CAD"),
    ("Mexico", "North America", "MXN"), ("UK", "Europe", "GBP"),
    ("Germany", "Europe", "EUR"), ("France", "Europe", "EUR"),
    ("Netherlands", "Europe", "EUR"), ("India", "Asia", "INR"),
    ("China", "Asia", "CNY"), ("Japan", "Asia", "JPY"),
    ("Vietnam", "Asia", "VND"), ("Singapore", "Asia", "SGD"),
    ("Brazil", "South America", "BRL"), ("Australia", "Oceania", "AUD"),
    ("UAE", "Middle East", "AED"),
]
countries = pd.DataFrame({
    "country_id": range(1, len(COUNTRY_DEFS) + 1),
    "country_name": [c[0] for c in COUNTRY_DEFS],
    "region_group": [c[1] for c in COUNTRY_DEFS],
    "currency": [c[2] for c in COUNTRY_DEFS],
})
save(countries, "countries")

# ----------------------------------------------------------------------
# 2. REGIONS  (2-4 per country)
# ----------------------------------------------------------------------
region_rows = []
region_id = 1
for _, c in countries.iterrows():
    n_regions = rng.integers(2, 5)
    for _ in range(n_regions):
        region_rows.append({
            "region_id": region_id,
            "country_id": c["country_id"],
            "region_name": f"{c['country_name']}-{fake.state() if c['country_name']=='USA' else fake.city()}",
            "latitude": round(rng.uniform(-55, 65), 4),
            "longitude": round(rng.uniform(-170, 170), 4),
        })
        region_id += 1
regions = pd.DataFrame(region_rows)
save(regions, "regions")

# ----------------------------------------------------------------------
# 3. WAREHOUSES  (1-2 per region, subset of regions)
# ----------------------------------------------------------------------
warehouse_rows = []
wid = 1
wh_regions = regions.sample(n=45, random_state=SEED, replace=False)
for _, r in wh_regions.iterrows():
    n_wh = rng.choice([1, 1, 1, 2], p=[0.55, 0.2, 0.1, 0.15])
    for _ in range(n_wh):
        capacity = int(rng.choice([50000, 80000, 120000, 200000, 300000],
                                   p=[0.25, 0.3, 0.25, 0.15, 0.05]))
        warehouse_rows.append({
            "warehouse_id": wid,
            "region_id": r["region_id"],
            "warehouse_name": f"WH-{r['region_name'][:12]}-{wid:03d}",
            "warehouse_type": rng.choice(["Distribution Center", "Fulfillment Center",
                                           "Cross-Dock", "Cold Storage"],
                                          p=[0.4, 0.35, 0.15, 0.1]),
            "capacity_units": capacity,
            "latitude": r["latitude"] + rng.uniform(-0.5, 0.5),
            "longitude": r["longitude"] + rng.uniform(-0.5, 0.5),
            "operational_since": pick_dates(1, date(2015, 1, 1), date(2022, 12, 31))[0],
        })
        wid += 1
warehouses = pd.DataFrame(warehouse_rows)
save(warehouses, "warehouses")

# ----------------------------------------------------------------------
# 4. SUPPLIERS  (with risk tiers driving downstream behavior)
# ----------------------------------------------------------------------
N_SUPPLIERS = 150
risk_tiers = rng.choice(["Low", "Medium", "High"], size=N_SUPPLIERS, p=[0.55, 0.32, 0.13])
reliability = np.clip(
    rng.normal(loc=np.select([risk_tiers == "Low", risk_tiers == "Medium", risk_tiers == "High"],
                              [0.93, 0.82, 0.65]),
               scale=0.05, size=N_SUPPLIERS), 0.3, 0.99)
suppliers = pd.DataFrame({
    "supplier_id": range(1, N_SUPPLIERS + 1),
    "supplier_name": [fake.company() for _ in range(N_SUPPLIERS)],
    "country_id": rng.choice(countries["country_id"], size=N_SUPPLIERS),
    "category": rng.choice(["Raw Materials", "Electronics Components", "Packaging",
                             "Finished Goods", "Textiles", "Logistics Services"],
                            size=N_SUPPLIERS),
    "risk_tier": risk_tiers,
    "reliability_score": np.round(reliability, 3),
    "avg_lead_time_days": np.round(np.select(
        [risk_tiers == "Low", risk_tiers == "Medium", risk_tiers == "High"],
        [rng.normal(7, 1.5, N_SUPPLIERS), rng.normal(12, 2.5, N_SUPPLIERS),
         rng.normal(21, 5, N_SUPPLIERS)]).clip(2, 60), 1),
    "onboarded_date": pick_dates(N_SUPPLIERS, date(2010, 1, 1), date(2024, 6, 30)),
})
save(suppliers, "suppliers")

# ----------------------------------------------------------------------
# 5. PRODUCTS  (ABC classification via simulated Pareto revenue share)
# ----------------------------------------------------------------------
N_PRODUCTS = 600
CATEGORIES = {
    "Electronics": (40, 900), "Apparel": (8, 150), "Home & Kitchen": (10, 300),
    "FMCG": (2, 40), "Furniture": (60, 1200), "Sports & Outdoors": (15, 400),
    "Toys": (5, 120), "Automotive Parts": (20, 600),
}
cat_choices = rng.choice(list(CATEGORIES.keys()), size=N_PRODUCTS,
                          p=[0.22, 0.18, 0.15, 0.13, 0.08, 0.1, 0.07, 0.07])
unit_costs = np.array([rng.uniform(*CATEGORIES[c]) for c in cat_choices])
margin = rng.uniform(1.25, 2.1, N_PRODUCTS)
unit_prices = unit_costs * margin

# Pareto weight -> ABC class (top 20% by simulated demand weight = A)
demand_weight = rng.pareto(a=1.5, size=N_PRODUCTS) + 0.01
abc_rank = pd.Series(demand_weight).rank(pct=True, ascending=False)
abc_class = np.select([abc_rank <= 0.2, abc_rank <= 0.5], ["A", "B"], default="C")

products = pd.DataFrame({
    "product_id": range(1, N_PRODUCTS + 1),
    "product_name": [f"{c} {fake.word().capitalize()} {fake.word().capitalize()}"
                      for c in cat_choices],
    "category": cat_choices,
    "unit_cost": np.round(unit_costs, 2),
    "unit_price": np.round(unit_prices, 2),
    "weight_kg": np.round(rng.uniform(0.1, 40, N_PRODUCTS), 2),
    "abc_class": abc_class,
    "demand_weight": np.round(demand_weight, 4),
    "launch_date": pick_dates(N_PRODUCTS, date(2015, 1, 1), date(2025, 6, 30)),
})
save(products, "products")

# ----------------------------------------------------------------------
# 6. CUSTOMERS
# ----------------------------------------------------------------------
N_CUSTOMERS = 50_000
customers = pd.DataFrame({
    "customer_id": range(1, N_CUSTOMERS + 1),
    "customer_name": [fake.name() for _ in range(N_CUSTOMERS)],
    "region_id": rng.choice(regions["region_id"], size=N_CUSTOMERS),
    "segment": rng.choice(["Enterprise", "SMB", "Retail", "Marketplace"],
                           size=N_CUSTOMERS, p=[0.05, 0.15, 0.55, 0.25]),
    "signup_date": pick_dates(N_CUSTOMERS, date(2018, 1, 1), END_DATE),
})
save(customers, "customers")

# ----------------------------------------------------------------------
# 7. EMPLOYEES
# ----------------------------------------------------------------------
N_EMPLOYEES = 800
employees = pd.DataFrame({
    "employee_id": range(1, N_EMPLOYEES + 1),
    "employee_name": [fake.name() for _ in range(N_EMPLOYEES)],
    "warehouse_id": rng.choice(warehouses["warehouse_id"], size=N_EMPLOYEES),
    "role": rng.choice(["Warehouse Associate", "Forklift Operator", "Inventory Analyst",
                         "Shift Supervisor", "Warehouse Manager", "Procurement Officer",
                         "Logistics Coordinator"],
                        size=N_EMPLOYEES, p=[0.35, 0.18, 0.12, 0.12, 0.05, 0.09, 0.09]),
    "hire_date": pick_dates(N_EMPLOYEES, date(2012, 1, 1), END_DATE),
})
save(employees, "employees")

# ----------------------------------------------------------------------
# 8. CARRIERS & 9. VEHICLES
# ----------------------------------------------------------------------
N_CARRIERS = 25
carriers = pd.DataFrame({
    "carrier_id": range(1, N_CARRIERS + 1),
    "carrier_name": [fake.company() + " Logistics" for _ in range(N_CARRIERS)],
    "mode": rng.choice(["Road", "Air", "Sea", "Rail"], size=N_CARRIERS, p=[0.55, 0.15, 0.2, 0.1]),
    "on_time_rate": np.round(rng.uniform(0.75, 0.98, N_CARRIERS), 3),
})
save(carriers, "carriers")

N_VEHICLES = 250
vehicles = pd.DataFrame({
    "vehicle_id": range(1, N_VEHICLES + 1),
    "carrier_id": rng.choice(carriers["carrier_id"], size=N_VEHICLES),
    "vehicle_type": rng.choice(["Truck-Small", "Truck-Large", "Van", "Cargo Ship", "Cargo Plane"],
                                size=N_VEHICLES, p=[0.35, 0.3, 0.2, 0.1, 0.05]),
    "capacity_kg": rng.choice([1000, 5000, 15000, 40000, 100000], size=N_VEHICLES),
})
save(vehicles, "vehicles")

# ----------------------------------------------------------------------
# 10. HOLIDAY CALENDAR (demand multiplier per country/date)
# ----------------------------------------------------------------------
HOLIDAY_NAMES = ["New Year", "Spring Festival", "Labor Day", "Independence Day",
                  "Thanksgiving", "Black Friday", "Christmas", "Diwali", "Eid",
                  "Regional Holiday"]
holiday_rows = []
for _, c in countries.iterrows():
    for year in [2023, 2024, 2025]:
        n_hol = rng.integers(4, 8)
        h_dates = pick_dates(n_hol, date(year, 1, 1), date(year, 12, 31))
        for d in h_dates:
            name = rng.choice(HOLIDAY_NAMES)
            mult = 1.8 if name in ("Black Friday", "Christmas") else round(rng.uniform(1.1, 1.5), 2)
            holiday_rows.append({
                "country_id": c["country_id"], "date": d,
                "holiday_name": name, "demand_multiplier": mult,
            })
holiday_calendar = pd.DataFrame(holiday_rows)
save(holiday_calendar, "holiday_calendar")

print("\nDimension tables complete. Continuing to time-series + fact tables...\n")

# persist objects needed by later stages via a lightweight cache
import pickle
with open(os.path.join(OUT_DIR, "_stage1_cache.pkl"), "wb") as f:
    pickle.dump({
        "countries": countries, "regions": regions, "warehouses": warehouses,
        "suppliers": suppliers, "products": products, "customers": customers,
        "employees": employees, "carriers": carriers, "vehicles": vehicles,
        "holiday_calendar": holiday_calendar,
    }, f)
