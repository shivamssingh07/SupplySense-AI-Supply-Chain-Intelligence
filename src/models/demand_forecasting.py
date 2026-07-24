"""
Model: Demand Forecasting
=========================
Predicts next-period demand_units per product x region using lag/rolling
features built in src/features/build_features.py (feat_demand table).

Validation: time-based split — train on 2023-2024, test on 2025 — never a
random shuffle, since a random split would leak future months into training
for a time-series target.
"""
from __future__ import annotations
import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb
import lightgbm as lgb

from src.config.settings import DB_PATH, MODELS_DIR, RANDOM_SEED, TRAIN_TEST_SPLIT_DATE
from src.models.train_utils import (
    regression_metrics, top_feature_importance, save_result, append_leaderboard, ModelResult,
)
from src.utils.logger import get_logger
import joblib

log = get_logger("models.demand_forecasting")

FEATURE_COLS = [
    "demand_lag_1", "demand_lag_3", "demand_lag_12",
    "rolling_avg_3mo", "rolling_avg_6mo", "rolling_std_6mo",
    "is_holiday_season", "mo", "unit_price", "category_enc", "abc_class_enc",
]
TARGET_COL = "demand_units"


def load_data() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("SELECT * FROM feat_demand").fetchdf()
    con.close()
    df["category_enc"] = LabelEncoder().fit_transform(df["category"])
    df["abc_class_enc"] = LabelEncoder().fit_transform(df["abc_class"])
    df = df.fillna(0)
    return df


def time_split(df: pd.DataFrame):
    train = df[df["month"] < TRAIN_TEST_SPLIT_DATE[:7]]
    test = df[df["month"] >= TRAIN_TEST_SPLIT_DATE[:7]]
    return train, test


def run() -> pd.DataFrame:
    df = load_data()
    train, test = time_split(df)
    log.info("Demand forecasting: train=%d rows (pre-%s), test=%d rows (post)",
              len(train), TRAIN_TEST_SPLIT_DATE, len(test))

    X_train, y_train = train[FEATURE_COLS], train[TARGET_COL]
    X_test, y_test = test[FEATURE_COLS], test[TARGET_COL]

    models = {
        "RandomForest": RandomForestRegressor(
            n_estimators=200, max_depth=10, random_state=RANDOM_SEED, n_jobs=-1
        ),
        "XGBoost": xgb.XGBRegressor(
            n_estimators=300, max_depth=6, learning_rate=0.05,
            random_state=RANDOM_SEED, n_jobs=-1
        ),
        "LightGBM": lgb.LGBMRegressor(
            n_estimators=300, max_depth=6, learning_rate=0.05,
            random_state=RANDOM_SEED, n_jobs=-1, verbose=-1
        ),
    }

    results = []
    for name, model in models.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        metrics = regression_metrics(y_test.values, preds)
        result = ModelResult(
            task="demand_forecasting", model_name=name, metrics=metrics,
            n_train=len(train), n_test=len(test),
            top_features=top_feature_importance(model, FEATURE_COLS),
        )
        save_result(result)
        results.append(result)
        joblib.dump(model, MODELS_DIR / f"demand_forecasting_{name}.joblib")

    leaderboard = append_leaderboard(results)
    best = min(results, key=lambda r: r.metrics["MAPE"])
    log.info("Best demand forecasting model: %s (MAPE=%.2f%%)", best.model_name, best.metrics["MAPE"])
    return leaderboard[leaderboard["task"] == "demand_forecasting"]


if __name__ == "__main__":
    lb = run()
    print(lb.to_string(index=False))
