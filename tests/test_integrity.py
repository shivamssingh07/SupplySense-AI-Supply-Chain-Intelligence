"""Integration test: referential integrity must hold across the live dataset.
This is the automated version of what CI (§13.3 in the docs) would run on
every push — if this fails, the build fails."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.database.integrity import check_all_foreign_keys


def test_all_foreign_keys_have_zero_orphans():
    results = check_all_foreign_keys()
    failed = [r for r in results if r["status"] == "FAIL"]
    assert not failed, f"{len(failed)} FK relationships have orphaned rows: {failed}"


def test_expected_number_of_relationships_checked():
    results = check_all_foreign_keys()
    assert len(results) == 35  # matches config.settings.FOREIGN_KEYS
