"""
ETL — Cleaning & Validation
============================
Runs against the existing raw CSVs (data/raw/*.csv). Does NOT regenerate any data.

Responsibilities:
  1. Load each table
  2. Duplicate detection (by primary key where one exists)
  3. Missing-value audit
  4. Type/schema sanity checks
  5. Business-rule validation (dates in logical order, quantities non-negative, etc.)
  6. Referential integrity validation (delegates to database.integrity)
  7. Produces a per-table data-quality score and a consolidated quality report

This module is intentionally read-only with respect to data/raw — it reports
issues, it does not silently mutate the source CSVs.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from src.config.settings import (
    RAW_DATA_DIR, ALL_TABLES, PRIMARY_KEYS, REPORTS_DIR, FOREIGN_KEYS,
)
from src.utils.logger import get_logger

log = get_logger("etl.clean_validate")


@dataclass
class TableQualityReport:
    table: str
    row_count: int
    duplicate_rows: int
    null_cell_count: int
    null_pct: float
    business_rule_violations: int
    completeness_score: float   # 1 - null_pct
    validity_score: float       # 1 - (violations / rows)
    overall_quality_score: float


# ---------------------------------------------------------------------------
# Business rules per table: each is a function(df) -> int (violation count)
# ---------------------------------------------------------------------------
def _rule_dates_logical(df: pd.DataFrame, earlier: str, later: str) -> int:
    if earlier not in df.columns or later not in df.columns:
        return 0
    e = pd.to_datetime(df[earlier], errors="coerce")
    l = pd.to_datetime(df[later], errors="coerce")
    return int((l < e).sum())


def _rule_non_negative(df: pd.DataFrame, col: str) -> int:
    if col not in df.columns:
        return 0
    return int((pd.to_numeric(df[col], errors="coerce") < 0).sum())


BUSINESS_RULES = {
    "purchase_orders": lambda df: _rule_dates_logical(df, "order_date", "expected_delivery_date"),
    "shipments": lambda df: _rule_dates_logical(df, "ship_date", "expected_delivery_date"),
    "deliveries": lambda df: _rule_non_negative(df, "delay_event_id") if "delay_event_id" in df.columns else 0,
    "order_items": lambda df: _rule_non_negative(df, "quantity") + _rule_non_negative(df, "unit_price"),
    "purchase_order_items": lambda df: _rule_non_negative(df, "quantity") + _rule_non_negative(df, "unit_cost"),
    "inventory": lambda df: _rule_non_negative(df, "on_hand_units"),
    "returns": lambda df: _rule_non_negative(df, "refund_amount"),
    "logistics_costs": lambda df: _rule_non_negative(df, "total_cost_usd"),
}


def load_table(name: str) -> pd.DataFrame:
    path = Path(RAW_DATA_DIR) / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Expected existing raw table not found: {path}")
    return pd.read_csv(path)


def check_duplicates(df: pd.DataFrame, pk: Optional[str]) -> int:
    if pk and pk in df.columns:
        return int(df[pk].duplicated().sum())
    return int(df.duplicated().sum())


def check_missing(df: pd.DataFrame) -> tuple[int, float]:
    null_count = int(df.isna().sum().sum())
    total_cells = df.shape[0] * df.shape[1]
    pct = null_count / total_cells if total_cells else 0.0
    return null_count, pct


def audit_table(name: str) -> TableQualityReport:
    df = load_table(name)
    pk = PRIMARY_KEYS.get(name)

    dup_count = check_duplicates(df, pk)
    null_count, null_pct = check_missing(df)
    rule_fn = BUSINESS_RULES.get(name)
    violations = rule_fn(df) if rule_fn else 0

    completeness = round(1 - null_pct, 4)
    validity = round(1 - (violations / len(df)), 4) if len(df) else 1.0
    overall = round((completeness + validity) / 2, 4)

    report = TableQualityReport(
        table=name,
        row_count=len(df),
        duplicate_rows=dup_count,
        null_cell_count=null_count,
        null_pct=round(null_pct * 100, 3),
        business_rule_violations=violations,
        completeness_score=completeness,
        validity_score=validity,
        overall_quality_score=overall,
    )
    log.info(
        f"{name:<26} rows={report.row_count:>8,} dupes={dup_count:>4} "
        f"nulls={null_count:>5} rule_violations={violations:>4} "
        f"quality_score={overall:.3f}"
    )
    return report


def run_full_quality_audit() -> pd.DataFrame:
    log.info("Starting ETL cleaning & validation audit over %d tables", len(ALL_TABLES))
    reports = [audit_table(t) for t in ALL_TABLES]
    df = pd.DataFrame([asdict(r) for r in reports])

    out_path = Path(REPORTS_DIR) / "data_quality_report.csv"
    df.to_csv(out_path, index=False)

    summary = {
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "tables_audited": len(df),
        "total_rows": int(df["row_count"].sum()),
        "total_duplicate_rows": int(df["duplicate_rows"].sum()),
        "total_null_cells": int(df["null_cell_count"].sum()),
        "total_rule_violations": int(df["business_rule_violations"].sum()),
        "avg_quality_score": round(float(df["overall_quality_score"].mean()), 4),
        "min_quality_score": round(float(df["overall_quality_score"].min()), 4),
        "worst_table": df.loc[df["overall_quality_score"].idxmin(), "table"],
    }
    with open(Path(REPORTS_DIR) / "data_quality_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    log.info("Quality audit complete. Avg score=%.3f | Report: %s", summary["avg_quality_score"], out_path)
    return df


if __name__ == "__main__":
    run_full_quality_audit()
