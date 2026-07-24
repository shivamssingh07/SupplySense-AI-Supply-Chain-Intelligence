"""
Reusable classification training routine, shared by:
  - delay_prediction.py
  - supplier_risk.py
  - stockout_prediction.py

Handles class imbalance via class_weight/scale_pos_weight where supported,
runs a 4-model comparison, and saves a SHAP summary plot for the best model
so every classification task gets explainability, not just a metric.
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import xgboost as xgb
import lightgbm as lgb
from catboost import CatBoostClassifier

from src.config.settings import MODELS_DIR, REPORTS_DIR, RANDOM_SEED
from src.models.train_utils import classification_metrics, top_feature_importance, save_result, ModelResult
from src.utils.logger import get_logger

log = get_logger("models.classification_suite")


def train_classification_suite(
    task_name: str,
    df: pd.DataFrame,
    feature_cols: List[str],
    target_col: str,
    time_split_col: str = None,
    time_split_value: str = None,
) -> pd.DataFrame:
    """Trains RF / XGBoost / LightGBM / CatBoost on the same split, evaluates
    all four with identical metrics, saves a SHAP summary for the best model,
    and returns a leaderboard DataFrame."""

    if time_split_col:
        train_df = df[df[time_split_col] < time_split_value]
        test_df = df[df[time_split_col] >= time_split_value]
        split_desc = f"time-based split on {time_split_col} < {time_split_value}"
    else:
        train_df, test_df = train_test_split(
            df, test_size=0.2, random_state=RANDOM_SEED, stratify=df[target_col]
        )
        split_desc = "80/20 stratified random split (no temporal ordering in this table)"

    X_train, y_train = train_df[feature_cols], train_df[target_col]
    X_test, y_test = test_df[feature_cols], test_df[target_col]
    pos_rate = y_train.mean()
    log.info(f"[{task_name}] {split_desc} | train={len(train_df)} test={len(test_df)} "
              f"| positive class rate={pos_rate:.3f}")

    scale_pos_weight = (1 - pos_rate) / max(pos_rate, 1e-6)

    models = {
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=8, class_weight="balanced",
            random_state=RANDOM_SEED, n_jobs=-1
        ),
        "XGBoost": xgb.XGBClassifier(
            n_estimators=300, max_depth=5, learning_rate=0.05,
            scale_pos_weight=scale_pos_weight, random_state=RANDOM_SEED,
            n_jobs=-1, eval_metric="logloss"
        ),
        "LightGBM": lgb.LGBMClassifier(
            n_estimators=300, max_depth=5, learning_rate=0.05,
            class_weight="balanced", random_state=RANDOM_SEED, n_jobs=-1, verbose=-1
        ),
        "CatBoost": CatBoostClassifier(
            iterations=300, depth=5, learning_rate=0.05,
            auto_class_weights="Balanced", random_state=RANDOM_SEED, verbose=False
        ),
    }

    results, fitted = [], {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        proba = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else None
        metrics = classification_metrics(y_test.values, preds, proba)
        result = ModelResult(
            task=task_name, model_name=name, metrics=metrics,
            n_train=len(train_df), n_test=len(test_df),
            top_features=top_feature_importance(model, feature_cols),
        )
        save_result(result)
        results.append(result)
        fitted[name] = model
        joblib.dump(model, Path(MODELS_DIR) / f"{task_name}_{name}.joblib")

    from src.models.train_utils import append_leaderboard
    leaderboard = append_leaderboard(results)

    # SHAP explainability for the best model by F1
    best_name = max(results, key=lambda r: r.metrics["F1"]).model_name
    log.info(f"[{task_name}] Best model by F1: {best_name} — generating SHAP summary")
    _save_shap_summary(task_name, best_name, fitted[best_name], X_test)

    return leaderboard[leaderboard["task"] == task_name]


def _save_shap_summary(task_name: str, model_name: str, model, X_sample: pd.DataFrame) -> None:
    try:
        sample = X_sample.sample(min(500, len(X_sample)), random_state=RANDOM_SEED)
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(sample)
        if isinstance(shap_values, list):  # some classifiers return per-class list
            shap_values = shap_values[1]

        plt.figure()
        shap.summary_plot(shap_values, sample, show=False, plot_size=(8, 5))
        out_path = Path(REPORTS_DIR) / "ml_results" / f"{task_name}__{model_name}__shap_summary.png"
        plt.tight_layout()
        plt.savefig(out_path, dpi=110)
        plt.close()
        log.info(f"SHAP summary saved: {out_path}")
    except Exception as e:
        log.warning(f"Could not generate SHAP summary for {task_name}/{model_name}: {e}")
