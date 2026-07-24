"""Model: Stockout Risk Prediction — is this warehouse x product position currently
at/below safety stock? Highly imbalanced target (~1.6% positive) — class weighting
is critical here, and Precision/Recall/F1 matter far more than accuracy.

IMPORTANT feature-leakage note: on_hand_units, reorder_point_units, and
days_of_supply are the literal inputs the label (below_safety_stock_flag) is
computed from — including them as features makes the task near-tautological
(a model trivially "solves" it at ROC-AUC ~0.99 by re-deriving the SQL rule
it was trained to predict, not by learning anything). They are deliberately
EXCLUDED here. What remains — demand behavior, category, ABC/XYZ class — are
genuine leading indicators available before a stockout, which is what a real
predictive model has to work from. This is also why the dataset can't support
true forward-looking stockout forecasting: inventory is a point-in-time
snapshot table, not a daily time series, so there's no "N days before
stockout" history to learn from. That's flagged as future scope."""
from __future__ import annotations
import duckdb
import pandas as pd
from sklearn.preprocessing import LabelEncoder

from src.config.settings import DB_PATH
from src.models.classification_suite import train_classification_suite
from src.utils.logger import get_logger

log = get_logger("models.stockout_prediction")

FEATURE_COLS = [
    "avg_daily_demand", "demand_coefficient_of_variation",
    "category_enc", "abc_class_enc", "xyz_class_enc",
]
TARGET_COL = "is_stockout_risk_label"


def load_data() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("SELECT * FROM feat_inventory").fetchdf()
    con.close()
    df["category_enc"] = LabelEncoder().fit_transform(df["category"])
    df["abc_class_enc"] = LabelEncoder().fit_transform(df["abc_class"])
    df["xyz_class_enc"] = LabelEncoder().fit_transform(df["xyz_class"].fillna("Y"))
    df["days_of_supply"] = df["days_of_supply"].fillna(df["days_of_supply"].median())
    df["demand_coefficient_of_variation"] = df["demand_coefficient_of_variation"].fillna(0)
    return df


def run() -> pd.DataFrame:
    df = load_data()
    return train_classification_suite(
        task_name="stockout_prediction",
        df=df,
        feature_cols=FEATURE_COLS,
        target_col=TARGET_COL,
    )


if __name__ == "__main__":
    lb = run()
    print(lb.to_string(index=False))
