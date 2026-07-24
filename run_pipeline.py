"""
run_pipeline.py
================
Single entry point that runs the entire SupplySense AI pipeline end to end,
in dependency order. Each stage must succeed before the next one starts —
this is what "everything must run successfully" means in practice: if a
stage fails, the pipeline stops here rather than silently continuing on
broken state.

Usage:
    python run_pipeline.py                  # full pipeline
    python run_pipeline.py --skip-ml         # everything except model training
                                              # (useful for fast iteration on SQL/features)
"""
from __future__ import annotations
import argparse
import sys
import time

from src.utils.logger import get_logger

log = get_logger("run_pipeline")


def run_stage(name: str, fn) -> None:
    log.info("=" * 70)
    log.info(f"STAGE: {name}")
    log.info("=" * 70)
    t0 = time.time()
    try:
        fn()
    except Exception:
        log.exception(f"STAGE FAILED: {name}")
        sys.exit(1)
    log.info(f"STAGE COMPLETE: {name} ({time.time() - t0:.1f}s)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-ml", action="store_true", help="Skip model training stages")
    args = parser.parse_args()

    from src.database.integrity import check_all_foreign_keys
    from src.etl.clean_validate import run_full_quality_audit
    from src.database.load_duckdb import build_database
    from src.database.query_runner import run_all_queries
    from src.features.build_features import build_all_features
    from src.recommendations.engine import generate_all_recommendations

    def stage_integrity():
        results = check_all_foreign_keys()
        failed = [r for r in results if r["status"] == "FAIL"]
        if failed:
            raise RuntimeError(f"{len(failed)} referential integrity checks failed")

    def stage_quality():
        run_full_quality_audit()

    def stage_database():
        build_database(overwrite=True)

    def stage_sql():
        results = run_all_queries()
        failed = [r for r in results if r.status == "FAIL"]
        if failed:
            raise RuntimeError(f"{len(failed)} SQL queries failed validation")

    def stage_features():
        build_all_features()

    def stage_ml():
        from src.models import demand_forecasting, delay_prediction, supplier_risk, stockout_prediction
        demand_forecasting.run()
        delay_prediction.run()
        supplier_risk.run()
        stockout_prediction.run()

    def stage_recommendations():
        generate_all_recommendations()

    run_stage("1/7 Referential Integrity Check", stage_integrity)
    run_stage("2/7 ETL Data Quality Audit", stage_quality)
    run_stage("3/7 Build DuckDB Database + Analytics Views", stage_database)
    run_stage("4/7 SQL Query Catalog Validation", stage_sql)
    run_stage("5/7 Feature Engineering", stage_features)
    if not args.skip_ml:
        run_stage("6/7 ML Model Training (4 tasks x up to 4 models each)", stage_ml)
    else:
        log.info("Skipping ML stage (--skip-ml)")
    run_stage("7/7 AI Recommendation Engine", stage_recommendations)

    log.info("=" * 70)
    log.info("PIPELINE COMPLETE — all stages passed.")
    log.info("=" * 70)


if __name__ == "__main__":
    main()
