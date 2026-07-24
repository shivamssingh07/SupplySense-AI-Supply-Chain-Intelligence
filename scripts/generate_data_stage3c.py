"""Stage 3c: shipments, deliveries, delay events, logistics costs, GPS tracking."""
import numpy as np
import pandas as pd
import pickle, os
from datetime import date, timedelta

SEED = 42
rng = np.random.default_rng(SEED + 5)
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

with open(os.path.join(OUT_DIR, "_stage1_cache.pkl"), "rb") as f:
    C = pickle.load(f)
warehouses, carriers, vehicles = C["warehouses"], C["carriers"], C["vehicles"]
regions, countries = C["regions"], C["countries"]

orders = pd.read_csv(os.path.join(OUT_DIR, "orders.csv"), parse_dates=["order_date"])
customers = pd.read_csv(os.path.join(OUT_DIR, "customers.csv"))
weather_daily = pd.read_csv(os.path.join(OUT_DIR, "weather_daily.csv"), parse_dates=["date"])
fuel_prices = pd.read_csv(os.path.join(OUT_DIR, "fuel_prices_daily.csv"), parse_dates=["date"])

START_DATE = date(2023, 1, 1)
END_DATE = date(2025, 12, 31)

def save(df, name):
    path = os.path.join(OUT_DIR, f"{name}.csv")
    df.to_csv(path, index=False)
    print(f"  {name:<28} {len(df):>9,} rows  -> {path}")

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlmb = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))

# ----------------------------------------------------------------------
# Shippable orders = Delivered / In Transit
# ----------------------------------------------------------------------
shippable = orders[orders["order_status"].isin(["Delivered", "In Transit"])].reset_index(drop=True)
N_SHIP = len(shippable)

wh_lookup = warehouses.set_index("warehouse_id")[["latitude", "longitude", "region_id"]]
cust_region = customers.set_index("customer_id")["region_id"]
region_latlon = regions.set_index("region_id")[["latitude", "longitude", "country_id"]]

origin_wh = shippable["warehouse_id"].map(wh_lookup["latitude"]).values
origin_lon = shippable["warehouse_id"].map(wh_lookup["longitude"]).values
origin_region = shippable["warehouse_id"].map(wh_lookup["region_id"]).values

cust_reg_id = shippable["customer_id"].map(cust_region).values
dest_lat = pd.Series(cust_reg_id).map(region_latlon["latitude"]).values
dest_lon = pd.Series(cust_reg_id).map(region_latlon["longitude"]).values
dest_country = pd.Series(cust_reg_id).map(region_latlon["country_id"]).values

distance_km = np.round(haversine(origin_wh, origin_lon, dest_lat, dest_lon), 1)
distance_km = np.clip(distance_km, 5, None)

carrier_idx = rng.integers(0, len(carriers), N_SHIP)
carrier_row = carriers.iloc[carrier_idx].reset_index(drop=True)
vehicle_choice = []
veh_by_carrier = vehicles.groupby("carrier_id")["vehicle_id"].apply(list).to_dict()
for cid in carrier_row["carrier_id"].values:
    opts = veh_by_carrier.get(cid, vehicles["vehicle_id"].values)
    vehicle_choice.append(rng.choice(opts))

# transit time driven by distance + mode speed
mode_speed_kmph = {"Road": 55, "Rail": 45, "Sea": 25, "Air": 700}
speed = carrier_row["mode"].map(mode_speed_kmph).values
base_transit_days = np.clip(distance_km / speed / 24 + rng.uniform(0.5, 1.5, N_SHIP), 0.5, 45)

processing_days = rng.integers(0, 3, N_SHIP)
ship_date = shippable["order_date"].values.astype("datetime64[D]") + processing_days.astype("timedelta64[D]")
expected_delivery = ship_date + np.round(base_transit_days).astype("timedelta64[D]")

# delay probability: carrier reliability + weather severity at origin on ship_date
ship_date_dt = pd.to_datetime(ship_date)
weather_key = pd.DataFrame({"region_id": origin_region, "date": ship_date_dt})
weather_merged = weather_key.merge(weather_daily, on=["region_id", "date"], how="left")
severity = weather_merged["severity_flag"].fillna(False).values.astype(bool)

carrier_delay_p = 1 - carrier_row["on_time_rate"].values
delay_p = np.clip(carrier_delay_p + severity * 0.25 + (distance_km > 8000) * 0.05, 0.02, 0.85)
is_delayed = rng.random(N_SHIP) < delay_p
delay_days = np.where(is_delayed, rng.integers(1, 10, N_SHIP), 0)

actual_delivery = expected_delivery + delay_days.astype("timedelta64[D]")
shipment_status = np.where(shippable["order_status"].values == "In Transit", "In Transit", "Delivered")

shipments = pd.DataFrame({
    "shipment_id": range(1, N_SHIP + 1),
    "order_id": shippable["order_id"].values,
    "warehouse_id": shippable["warehouse_id"].values,
    "carrier_id": carrier_row["carrier_id"].values,
    "vehicle_id": vehicle_choice,
    "ship_date": ship_date_dt,
    "expected_delivery_date": pd.to_datetime(expected_delivery),
    "distance_km": distance_km,
    "shipment_status": shipment_status,
})
save(shipments, "shipments")

# ----------------------------------------------------------------------
# DELIVERIES (1:1 with shipments that are "Delivered")
# ----------------------------------------------------------------------
delivered_mask = shipment_status == "Delivered"
deliveries = pd.DataFrame({
    "delivery_id": range(1, delivered_mask.sum() + 1),
    "shipment_id": shipments.loc[delivered_mask, "shipment_id"].values,
    "actual_delivery_date": pd.to_datetime(actual_delivery)[delivered_mask],
    "on_time_flag": ~is_delayed[delivered_mask],
    "delivery_status": np.where(is_delayed[delivered_mask], "Delayed", "On Time"),
})
save(deliveries, "deliveries")

# ----------------------------------------------------------------------
# DELAY EVENTS
# ----------------------------------------------------------------------
delay_mask = is_delayed & delivered_mask
DELAY_REASONS = ["Weather", "Customs Clearance", "Carrier Capacity", "Vehicle Breakdown",
                  "Warehouse Congestion", "Documentation Error", "Route Disruption"]
delay_events = pd.DataFrame({
    "delay_event_id": range(1, delay_mask.sum() + 1),
    "shipment_id": shipments.loc[delay_mask, "shipment_id"].values,
    "delay_days": delay_days[delay_mask],
    "delay_reason": rng.choice(DELAY_REASONS, size=delay_mask.sum(),
                                p=[0.22, 0.15, 0.18, 0.12, 0.13, 0.1, 0.1]),
})
save(delay_events, "delay_events")

# ----------------------------------------------------------------------
# LOGISTICS COSTS
# ----------------------------------------------------------------------
dest_country_series = pd.Series(dest_country)
fuel_key = pd.DataFrame({"country_id": dest_country_series.values, "date": ship_date_dt})
fuel_merged = fuel_key.merge(fuel_prices, on=["country_id", "date"], how="left")
fuel_price = fuel_merged["fuel_price_usd_per_liter"].fillna(fuel_prices["fuel_price_usd_per_liter"].mean()).values

fuel_cost = distance_km * 0.35 * fuel_price
labor_cost = rng.uniform(15, 80, N_SHIP) + distance_km * 0.01
handling_cost = rng.uniform(5, 40, N_SHIP)
total_cost = fuel_cost + labor_cost + handling_cost

logistics_costs = pd.DataFrame({
    "shipment_id": shipments["shipment_id"].values,
    "fuel_cost_usd": np.round(fuel_cost, 2),
    "labor_cost_usd": np.round(labor_cost, 2),
    "handling_cost_usd": np.round(handling_cost, 2),
    "total_cost_usd": np.round(total_cost, 2),
})
save(logistics_costs, "logistics_costs")

# ----------------------------------------------------------------------
# GPS TRACKING (sampled shipments get 3-5 pings interpolated along route)
# ----------------------------------------------------------------------
sample_ships = shipments.sample(frac=0.22, random_state=SEED)
gps_rows = []
ping_id = 1
o_lat_map = dict(zip(shipments["shipment_id"], origin_wh))
o_lon_map = dict(zip(shipments["shipment_id"], origin_lon))
d_lat_map = dict(zip(shipments["shipment_id"], dest_lat))
d_lon_map = dict(zip(shipments["shipment_id"], dest_lon))

for _, s in sample_ships.iterrows():
    n_pings = rng.integers(2, 6)
    olat, olon = o_lat_map[s["shipment_id"]], o_lon_map[s["shipment_id"]]
    dlat, dlon = d_lat_map[s["shipment_id"]], d_lon_map[s["shipment_id"]]
    for i in range(n_pings):
        frac = (i + 1) / (n_pings + 1)
        lat = olat + (dlat - olat) * frac + rng.normal(0, 0.3)
        lon = olon + (dlon - olon) * frac + rng.normal(0, 0.3)
        ts = pd.Timestamp(s["ship_date"]) + pd.Timedelta(hours=int(frac * 24 * 10))
        gps_rows.append((ping_id, s["shipment_id"], round(lat, 4), round(lon, 4), ts))
        ping_id += 1

gps_tracking = pd.DataFrame(gps_rows, columns=["ping_id", "shipment_id", "latitude", "longitude", "timestamp"])
save(gps_tracking, "gps_tracking")

print("\nStage 3c complete.")
