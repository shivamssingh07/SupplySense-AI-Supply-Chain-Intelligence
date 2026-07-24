"""
Shared ML training utilities.
Every model script in src/models/ uses these so evaluation methodology is
identical across tasks (fair model comparison) and every run is logged the
same way.
"""
from __future__ import annotations
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error,
    precision_score, recall_score, f1_score, roc_auc_score,
)

from src.config.settings import MODELS_DIR, REPORTS_DIR, RANDOM_SEED
from src.utils.logger import get_logger

log = get_logger("models.train_utils")


@dataclass
class ModelResult:
    task: str
    model_name: str
    metrics: Dict[str, float]
    n_train: int
    n_test: int
    top_features: Dict[str, float]


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def regression_metrics(y_true, y_pred) -> Dict[str, float]:
    return {
        "MAE": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "RMSE": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 4),
        "MAPE": round(mape(np.asarray(y_true), np.asarray(y_pred)), 4),
    }


def classification_metrics(y_true, y_pred, y_proba=None) -> Dict[str, float]:
    out = {
        "Precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "Recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "F1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }
    if y_proba is not None and len(set(y_true)) > 1:
        out["ROC_AUC"] = round(float(roc_auc_score(y_true, y_proba)), 4)
    return out


def top_feature_importance(model, feature_names, top_n: int = 10) -> Dict[str, float]:
    importances = None
    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    if importances is None:
        return {}
    pairs = sorted(zip(feature_names, importances), key=lambda x: -x[1])[:top_n]
    return {f: round(float(v), 5) for f, v in pairs}


def save_result(result: ModelResult) -> None:
    out_dir = Path(REPORTS_DIR) / "ml_results"
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"{result.task}__{result.model_name}.json"
    with open(path, "w") as f:
        json.dump(asdict(result), f, indent=2)
    log.info(f"[{result.task}] {result.model_name:<20} {result.metrics}")


def append_leaderboard(results: list[ModelResult]) -> pd.DataFrame:
    rows = []
    for r in results:
        row = {"task": r.task, "model": r.model_name, "n_train": r.n_train, "n_test": r.n_test}
        row.update(r.metrics)
        rows.append(row)
    df = pd.DataFrame(rows)
    out_path = Path(REPORTS_DIR) / "ml_leaderboard.csv"
    if out_path.exists():
        existing = pd.read_csv(out_path)
        existing = existing[~existing["task"].isin(df["task"].unique())]
        df = pd.concat([existing, df], ignore_index=True)
    df.to_csv(out_path, index=False)
    return df
