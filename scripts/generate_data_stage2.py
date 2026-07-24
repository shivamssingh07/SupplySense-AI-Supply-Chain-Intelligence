"""Stage 2: time-series tables (weather, fuel prices, demand history)."""
import numpy as np
import pandas as pd
import pickle, os
from datetime import date

SEED = 42
rng = np.random.default_rng(SEED + 2)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
with open(os.path.join(OUT_DIR, "_stage1_cache.pkl"), "rb") as f:
    C = pickle.load(f)
regions, countries, products = C["regions"], C["countries"], C["products"]

START_DATE = date(2023, 1, 1)
END_DATE = date(2025, 12, 31)
ALL_DATES = pd.date_range(START_DATE, END_DATE, freq="D")

def save(df, name):
    path = os.path.join(OUT_DIR, f"{name}.csv")
    df.to_csv(path, index=False)
    print(f"  {name:<28} {len(df):>9,} rows  -> {path}")

# ----------------------------------------------------------------------
# WEATHER DAILY (region x day) — latitude drives baseline temp + seasonality
# ----------------------------------------------------------------------
rows = []
day_of_year = ALL_DATES.dayofyear.values
seasonal = -np.cos(2 * np.pi * day_of_year / 365.25)  # -1 (winter) .. +1 (summer), N hemisphere
for _, r in regions.iterrows():
    hemi_sign = 1 if r["latitude"] >= 0 else -1
    lat_factor = abs(r["latitude"]) / 90.0
    base_temp = 28 - lat_factor * 35  # warmer near equator
    temp = base_temp + hemi_sign * seasonal * (8 + lat_factor * 12) + rng.normal(0, 3, len(ALL_DATES))
    severity_p = np.clip(0.05 + lat_factor * 0.15 + (np.abs(seasonal) > 0.7) * 0.05, 0.03, 0.35)
    severity = rng.random(len(ALL_DATES)) < severity_p
    condition = np.where(severity,
                          rng.choice(["Storm", "Heavy Rain", "Snow", "Heatwave", "Fog"], size=len(ALL_DATES)),
                          rng.choice(["Clear", "Partly Cloudy", "Light Rain"], size=len(ALL_DATES),
                                     p=[0.55, 0.3, 0.15]))
    rows.append(pd.DataFrame({
        "region_id": r["region_id"], "date": ALL_DATES,
        "temperature_c": np.round(temp, 1),
        "condition": condition,
        "severity_flag": severity,
    }))
weather_daily = pd.concat(rows, ignore_index=True)
save(weather_daily, "weather_daily")

# ----------------------------------------------------------------------
# FUEL PRICES DAILY (country x day) — random walk + mild global trend
# ----------------------------------------------------------------------
rows = []
for _, c in countries.iterrows():
    base = rng.uniform(0.9, 1.6)
    walk = np.cumsum(rng.normal(0, 0.01, len(ALL_DATES)))
    trend = np.linspace(0, rng.uniform(-0.1, 0.35), len(ALL_DATES))
    price = base + walk + trend
    price = np.clip(price, 0.5, None)
    rows.append(pd.DataFrame({
        "country_id": c["country_id"], "date": ALL_DATES,
        "fuel_price_usd_per_liter": np.round(price, 3),
    }))
fuel_prices_daily = pd.concat(rows, ignore_index=True)
save(fuel_prices_daily, "fuel_prices_daily")

# ----------------------------------------------------------------------
# DEMAND HISTORY (product x region x month) — sampled subset of regions
# per product to keep table in target range; seasonality by category.
# ----------------------------------------------------------------------
months = pd.period_range(START_DATE, END_DATE, freq="M")
CATEGORY_SEASONALITY = {
    "Electronics": lambda m: 1.0 + 0.35 * (m.month in (11, 12)) + 0.1 * (m.month in (6, 7)),
    "Apparel": lambda m: 1.0 + 0.25 * (m.month in (3, 4, 9, 10)) + 0.15 * (m.month in (11, 12)),
    "Home & Kitchen": lambda m: 1.0 + 0.2 * (m.month in (11, 12, 1)),
    "FMCG": lambda m: 1.0 + 0.05 * np.sin(m.month),
    "Furniture": lambda m: 1.0 + 0.15 * (m.month in (5, 6, 7)),
    "Sports & Outdoors": lambda m: 1.0 + 0.3 * (m.month in (5, 6, 7, 8)),
    "Toys": lambda m: 1.0 + 0.6 * (m.month == 12) + 0.1 * (m.month == 11),
    "Automotive Parts": lambda m: 1.0 + 0.1 * (m.month in (3, 4, 10, 11)),
}

# each product gets demand modeled in a sample of regions proportional to its demand_weight
region_ids = regions["region_id"].values
n_regions_per_product = 6
rows = []
for _, p in products.iterrows():
    assigned_regions = rng.choice(region_ids, size=n_regions_per_product, replace=False)
    base_units = max(5, p["demand_weight"] * rng.uniform(80, 150))
    seas_fn = CATEGORY_SEASONALITY[p["category"]]
    for reg in assigned_regions:
        reg_share = rng.uniform(0.6, 1.4)
        for m in months:
            seasonal_mult = seas_fn(m)
            noise = rng.normal(1, 0.12)
            growth = 1 + 0.015 * (m.year - 2023)  # mild YoY growth
            units = max(0, base_units * reg_share * seasonal_mult * growth * noise)
            rows.append((p["product_id"], reg, str(m), round(units, 1)))

demand_history = pd.DataFrame(rows, columns=["product_id", "region_id", "month", "demand_units"])
save(demand_history, "demand_history")

print("\nStage 2 complete.")
