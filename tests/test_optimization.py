"""Unit tests for optimization formulas (deterministic, hand-verifiable math)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.optimization.inventory_optimization import (
    economic_order_quantity, safety_stock, reorder_point,
)


def test_eoq_matches_wilson_formula():
    result = economic_order_quantity(annual_demand=12000, unit_cost=25.0,
                                      ordering_cost=75.0, holding_cost_pct=0.22)
    expected = math.sqrt((2 * 12000 * 75) / (25.0 * 0.22))
    assert abs(result.eoq_units - round(expected, 1)) < 0.5


def test_eoq_zero_demand_returns_zero():
    result = economic_order_quantity(annual_demand=0, unit_cost=10.0)
    assert result.eoq_units == 0.0
    assert result.total_annual_cost == 0.0


def test_safety_stock_zero_variability_is_zero():
    ss = safety_stock(avg_daily_demand=50, demand_std=0, lead_time_days=7, lead_time_std=0)
    assert ss == 0.0


def test_safety_stock_increases_with_demand_variability():
    ss_low = safety_stock(avg_daily_demand=50, demand_std=5, lead_time_days=7)
    ss_high = safety_stock(avg_daily_demand=50, demand_std=20, lead_time_days=7)
    assert ss_high > ss_low


def test_reorder_point_includes_safety_stock():
    ss = 100.0
    rop = reorder_point(avg_daily_demand=40, lead_time_days=10, safety_stock_units=ss)
    assert rop == 40 * 10 + ss


def test_reorder_point_zero_demand():
    rop = reorder_point(avg_daily_demand=0, lead_time_days=10, safety_stock_units=50)
    assert rop == 50
