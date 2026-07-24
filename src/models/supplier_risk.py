"""Model: Supplier Risk Prediction — will this supplier be high-risk (top-quartile
delay rate or financial impact)? Random split is used (no per-supplier time series)."""
from __future__ import annotations
import duckdb
import pandas as pd
from sklearn.preprocessing import LabelEncoder

from src.config.settings import DB_PATH
from src.models.classification_suite import train_classification_suite
from src.utils.logger import get_logger

log = get_logger("models.supplier_risk")

FEATURE_COLS = [
    "reliability_score", "avg_lead_time_days", "days_since_onboarded",
    "total_pos", "active_contract_count", "avg_contracted_sla_pct", "category_enc",
]
TARGET_COL = "is_high_risk_label"


def load_data() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("SELECT * FROM feat_supplier").fetchdf()
    con.close()
    df["category_enc"] = LabelEncoder().fit_transform(df["category"])
    return df


def run() -> pd.DataFrame:
    df = load_data()
    return train_classification_suite(
        task_name="supplier_risk",
        df=df,
        feature_cols=FEATURE_COLS,
        target_col=TARGET_COL,
    )


if __name__ == "__main__":
    lb = run()
    print(lb.to_string(index=False))
