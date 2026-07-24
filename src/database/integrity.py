"""
Referential Integrity Checker
==============================
Validates every foreign key relationship declared in config.settings.FOREIGN_KEYS
against the raw CSVs. This is the same logic used during Phase 1 development,
now packaged as a reusable module the pipeline calls on every run.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import List, Dict

import pandas as pd

from src.config.settings import RAW_DATA_DIR, FOREIGN_KEYS, REPORTS_DIR
from src.utils.logger import get_logger

log = get_logger("database.integrity")


def _load(table: str) -> pd.DataFrame:
    return pd.read_csv(Path(RAW_DATA_DIR) / f"{table}.csv")


def check_all_foreign_keys() -> List[Dict]:
    log.info("Running referential integrity checks on %d relationships", len(FOREIGN_KEYS))
    results = []
    cache: Dict[str, pd.DataFrame] = {}

    def get(table: str) -> pd.DataFrame:
        if table not in cache:
            cache[table] = _load(table)
        return cache[table]

    for child_tbl, child_col, parent_tbl, parent_col in FOREIGN_KEYS:
        child = get(child_tbl)
        parent = get(parent_tbl)
        orphans = int((~child[child_col].isin(parent[parent_col])).sum())
        results.append({
            "child_table": child_tbl, "child_column": child_col,
            "parent_table": parent_tbl, "parent_column": parent_col,
            "orphan_count": orphans, "status": "PASS" if orphans == 0 else "FAIL",
        })
        level = log.info if orphans == 0 else log.error
        level(f"{child_tbl}.{child_col} -> {parent_tbl}.{parent_col}: "
              f"{orphans} orphans [{'PASS' if orphans == 0 else 'FAIL'}]")

    n_fail = sum(1 for r in results if r["status"] == "FAIL")
    log.info("Integrity check complete: %d/%d passed", len(results) - n_fail, len(results))

    out_path = Path(REPORTS_DIR) / "referential_integrity_report.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    return results


if __name__ == "__main__":
    res = check_all_foreign_keys()
    failed = [r for r in res if r["status"] == "FAIL"]
    if failed:
        raise SystemExit(f"{len(failed)} referential integrity checks FAILED — see reports/referential_integrity_report.json")
    print(f"All {len(res)} referential integrity checks passed.")
