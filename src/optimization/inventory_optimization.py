"""
Optimization Module
====================
Classical operations-research formulas (not ML) — these are exact, well-known
closed-form calculations, so unlike the ML models above there's no "accuracy"
to report; correctness is verified against the textbook formulas directly.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

from src.config.settings import BUSINESS_RULES


@dataclass
class EOQResult:
    product_id: int
    annual_demand: float
    eoq_units: float
    orders_per_year: float
    total_annual_cost: float


def economic_order_quantity(annual_demand: float, unit_cost: float,
                             ordering_cost: float = None, holding_cost_pct: float = None) -> EOQResult:
    """Classic Wilson EOQ formula: Q* = sqrt(2 * D * S / H)
    D = annual demand, S = fixed cost per order, H = annual holding cost per unit."""
    ordering_cost = ordering_cost or BUSINESS_RULES.ordering_cost_usd
    holding_cost_pct = holding_cost_pct or BUSINESS_RULES.holding_cost_pct_of_unit_cost
    H = unit_cost * holding_cost_pct

    if annual_demand <= 0 or H <= 0:
        return EOQResult(0, annual_demand, 0.0, 0.0, 0.0)

    eoq = math.sqrt((2 * annual_demand * ordering_cost) / H)
    orders_per_year = annual_demand / eoq if eoq > 0 else 0
    total_cost = (annual_demand / eoq) * ordering_cost + (eoq / 2) * H if eoq > 0 else 0

    return EOQResult(
        product_id=0, annual_demand=annual_demand, eoq_units=round(eoq, 1),
        orders_per_year=round(orders_per_year, 2), total_annual_cost=round(total_cost, 2),
    )


def safety_stock(avg_daily_demand: float, demand_std: float, lead_time_days: float,
                  lead_time_std: float = 0.0, service_level_z: float = None) -> float:
    """Standard safety-stock formula accounting for both demand variability and
    lead-time variability:
        SS = z * sqrt( (lead_time * demand_std^2) + (avg_demand^2 * lead_time_std^2) )
    Reduces to SS = z * demand_std * sqrt(lead_time) when lead time is constant."""
    z = service_level_z or BUSINESS_RULES.default_service_level_z
    variance = (lead_time_days * demand_std ** 2) + ((avg_daily_demand ** 2) * (lead_time_std ** 2))
    return round(z * math.sqrt(max(variance, 0)), 1)


def reorder_point(avg_daily_demand: float, lead_time_days: float, safety_stock_units: float) -> float:
    """ROP = (average daily demand x lead time) + safety stock."""
    return round(avg_daily_demand * lead_time_days + safety_stock_units, 1)


if __name__ == "__main__":
    # Worked example, verifiable by hand against the textbook formula
    eoq = economic_order_quantity(annual_demand=12000, unit_cost=25.0)
    print("EOQ example (D=12000/yr, unit_cost=$25):", eoq)

    ss = safety_stock(avg_daily_demand=40, demand_std=12, lead_time_days=10, lead_time_std=2)
    print("Safety stock example:", ss)

    rop = reorder_point(avg_daily_demand=40, lead_time_days=10, safety_stock_units=ss)
    print("Reorder point example:", rop)
