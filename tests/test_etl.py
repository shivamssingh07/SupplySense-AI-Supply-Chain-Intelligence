"""Unit tests for ETL cleaning & validation logic."""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.etl.clean_validate import check_duplicates, check_missing, _rule_dates_logical, _rule_non_negative


def test_check_duplicates_by_pk_detects_dupes():
    df = pd.DataFrame({"id": [1, 2, 2, 3], "val": ["a", "b", "c", "d"]})
    assert check_duplicates(df, "id") == 1


def test_check_duplicates_no_pk_falls_back_to_full_row():
    df = pd.DataFrame({"a": [1, 1, 2], "b": [1, 1, 2]})
    assert check_duplicates(df, None) == 1


def test_check_missing_counts_nulls():
    df = pd.DataFrame({"a": [1, None, 3], "b": [None, None, 3]})
    null_count, pct = check_missing(df)
    assert null_count == 3
    assert abs(pct - 0.5) < 1e-9


def test_rule_dates_logical_flags_reversed_dates():
    df = pd.DataFrame({
        "order_date": ["2024-01-01", "2024-01-10"],
        "expected_delivery_date": ["2024-01-05", "2024-01-05"],  # second row is reversed
    })
    violations = _rule_dates_logical(df, "order_date", "expected_delivery_date")
    assert violations == 1


def test_rule_non_negative_flags_negatives():
    df = pd.DataFrame({"quantity": [5, -2, 10, -1]})
    assert _rule_non_negative(df, "quantity") == 2


def test_rule_non_negative_missing_column_returns_zero():
    df = pd.DataFrame({"other_col": [1, 2, 3]})
    assert _rule_non_negative(df, "quantity") == 0
