"""Model: Delivery Delay Prediction — will an in-transit shipment arrive late?"""
from __future__ import annotations
import duckdb
import pandas as pd
from sklearn.preprocessing import LabelEncoder

from src.config.settings import DB_PATH, TRAIN_TEST_SPLIT_DATE
from src.models.classification_suite import train_classification_suite
from src.utils.logger import get_logger

log = get_logger("models.delay_prediction")

FEATURE_COLS = [
    "distance_km", "carrier_historical_on_time_rate", "ship_day_of_week",
    "ship_month", "is_holiday_season", "origin_weather_severe_enc",
    "origin_temperature_c", "fuel_price_usd_per_liter", "carrier_mode_enc",
]
TARGET_COL = "is_delayed_label"


def load_data() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("SELECT * FROM feat_shipment").fetchdf()
    con.close()
    df["carrier_mode_enc"] = LabelEncoder().fit_transform(df["carrier_mode"])
    df["origin_weather_severe_enc"] = df["origin_weather_severe"].astype(int)
    df["ship_date"] = pd.to_datetime(df["ship_date"])
    df["ship_month_str"] = df["ship_date"].dt.strftime("%Y-%m")
    df = df.fillna({"origin_temperature_c": df["origin_temperature_c"].median(),
                     "fuel_price_usd_per_liter": df["fuel_price_usd_per_liter"].median()})
    return df


def run() -> pd.DataFrame:
    df = load_data()
    return train_classification_suite(
        task_name="delay_prediction",
        df=df,
        feature_cols=FEATURE_COLS,
        target_col=TARGET_COL,
        time_split_col="ship_month_str",
        time_split_value=TRAIN_TEST_SPLIT_DATE[:7],
    )


if __name__ == "__main__":
    lb = run()
    print(lb.to_string(index=False))
