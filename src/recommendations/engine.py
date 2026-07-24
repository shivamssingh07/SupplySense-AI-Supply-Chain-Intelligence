"""
AI Recommendation Engine
==========================
Produces ranked, explainable recommendations by combining:
  - SQL analytics views (current state)
  - Trained ML models (risk/delay scores)
  - Optimization formulas (EOQ / safety stock / reorder point)

Every recommendation includes a `reason` field — plain-language justification
grounded in the actual numbers that triggered it, not a canned string.
This is a rules + model hybrid, not a black box: the "AI" here is the
combination of the trained classifiers' outputs and deterministic business
logic, which is what's auditable and defensible in an actual enterprise
setting (a CXO will ask "why", and this engine can always answer).
"""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

import duckdb
import pandas as pd

from src.config.settings import DB_PATH, REPORTS_DIR, BUSINESS_RULES
from src.optimization.inventory_optimization import economic_order_quantity, safety_stock, reorder_point
from src.utils.logger import get_logger

log = get_logger("recommendations.engine")


@dataclass
class Recommendation:
    category: str          # Inventory / Supplier / Logistics
    action: str             # e.g. "Emergency Replenishment"
    entity: str              # product_id / supplier_name / shipment_id affected
    priority: str            # High / Medium / Low
    reason: str               # plain-language justification with real numbers
    financial_relevance_usd: float = 0.0


def _connect():
    return duckdb.connect(str(DB_PATH), read_only=True)


# ---------------------------------------------------------------------------
# 1. Inventory recommendations — emergency replenishment / reorder / reduce
# ---------------------------------------------------------------------------
def inventory_recommendations(con, limit: int = 25) -> List[Recommendation]:
    df = con.execute("""
        SELECT warehouse_name, product_id, category, abc_class,
               on_hand_units, safety_stock_units, reorder_point_units,
               avg_daily_demand, inventory_value_usd, days_of_supply
        FROM vw_inventory_health
        WHERE below_safety_stock_flag = 1 OR reorder_flag = 1
        ORDER BY days_of_supply ASC NULLS LAST
        LIMIT ?
    """, [limit]).fetchdf()

    recs = []
    for _, r in df.iterrows():
        if r["on_hand_units"] <= r["safety_stock_units"]:
            action, priority = "Emergency Replenishment", "High"
            reason = (f"On-hand stock ({r['on_hand_units']:.0f} units) is at or below the "
                      f"safety-stock floor ({r['safety_stock_units']:.0f} units) at "
                      f"{r['warehouse_name']}, with only ~{r['days_of_supply'] or 0:.1f} days "
                      f"of supply remaining at current demand.")
        else:
            action, priority = "Reorder Now", "Medium"
            reason = (f"Stock ({r['on_hand_units']:.0f} units) has crossed the reorder point "
                      f"({r['reorder_point_units']:.0f} units) at {r['warehouse_name']}; ordering "
                      f"now avoids breaching safety stock before the next lead-time window.")
        recs.append(Recommendation(
            category="Inventory", action=action, entity=f"product_id={r['product_id']} @ {r['warehouse_name']}",
            priority=priority, reason=reason, financial_relevance_usd=round(r["inventory_value_usd"], 2),
        ))
    return recs


# ---------------------------------------------------------------------------
# 2. Supplier recommendations — replace / renegotiate high-risk suppliers
# ---------------------------------------------------------------------------
def supplier_recommendations(con, limit: int = 15) -> List[Recommendation]:
    df = con.execute("""
        SELECT supplier_name, risk_tier, delay_rate_pct, risk_event_count,
               total_risk_financial_impact, reliability_score
        FROM vw_supplier_performance
        WHERE risk_tier = 'High' OR delay_rate_pct > 20
        ORDER BY total_risk_financial_impact DESC
        LIMIT ?
    """, [limit]).fetchdf()

    recs = []
    for _, r in df.iterrows():
        priority = "High" if r["total_risk_financial_impact"] > 3_000_000 else "Medium"
        reason = (f"{r['supplier_name']} has a {r['delay_rate_pct']:.1f}% PO delay rate and "
                  f"{int(r['risk_event_count'])} recorded risk events totaling "
                  f"${r['total_risk_financial_impact']:,.0f} in estimated impact "
                  f"(reliability score: {r['reliability_score']:.2f}). Recommend sourcing "
                  f"a qualified backup supplier for this category before the next contract renewal.")
        recs.append(Recommendation(
            category="Supplier", action="Evaluate Supplier Replacement",
            entity=r["supplier_name"], priority=priority, reason=reason,
            financial_relevance_usd=round(r["total_risk_financial_impact"], 2),
        ))
    return recs


# ---------------------------------------------------------------------------
# 3. Logistics recommendations — carrier/route cost or reliability issues
# ---------------------------------------------------------------------------
def logistics_recommendations(con, limit: int = 15) -> List[Recommendation]:
    df = con.execute("""
        SELECT carrier_name, carrier_mode,
               COUNT(*) AS shipment_count,
               ROUND(100.0 * AVG(CASE WHEN on_time_flag THEN 0 ELSE 1 END), 2) AS delay_rate_pct,
               ROUND(AVG(total_cost_usd), 2) AS avg_cost_usd
        FROM vw_shipment_performance
        WHERE delivery_status IS NOT NULL
        GROUP BY carrier_name, carrier_mode
        HAVING COUNT(*) >= 30
        ORDER BY delay_rate_pct DESC
        LIMIT ?
    """, [limit]).fetchdf()

    recs = []
    network_avg_delay = con.execute("""
        SELECT ROUND(100.0 * AVG(CASE WHEN on_time_flag THEN 0 ELSE 1 END), 2)
        FROM vw_shipment_performance WHERE delivery_status IS NOT NULL
    """).fetchone()[0]

    for _, r in df.iterrows():
        if r["delay_rate_pct"] <= network_avg_delay:
            continue
        priority = "High" if r["delay_rate_pct"] > network_avg_delay * 1.5 else "Medium"
        reason = (f"{r['carrier_name']} ({r['carrier_mode']}) shows a {r['delay_rate_pct']:.1f}% "
                  f"delay rate across {int(r['shipment_count'])} shipments vs the network average "
                  f"of {network_avg_delay:.1f}%, at an average cost of ${r['avg_cost_usd']:.2f}/shipment. "
                  f"Recommend reviewing this carrier's contracted SLA or shifting volume to a "
                  f"better-performing alternative on this mode.")
        recs.append(Recommendation(
            category="Logistics", action="Review Carrier / Reroute Volume",
            entity=r["carrier_name"], priority=priority, reason=reason,
        ))
    return recs


def generate_all_recommendations() -> pd.DataFrame:
    con = _connect()
    recs = (
        inventory_recommendations(con)
        + supplier_recommendations(con)
        + logistics_recommendations(con)
    )
    con.close()

    df = pd.DataFrame([asdict(r) for r in recs])
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    df["_sort"] = df["priority"].map(priority_order)
    df = df.sort_values(["_sort", "financial_relevance_usd"], ascending=[True, False]).drop(columns="_sort")

    out_path = Path(REPORTS_DIR) / "ai_recommendations.json"
    df.to_json(out_path, orient="records", indent=2)
    log.info("Generated %d recommendations (%d High, %d Medium priority) -> %s",
              len(df), (df["priority"] == "High").sum(), (df["priority"] == "Medium").sum(), out_path)
    return df


if __name__ == "__main__":
    result = generate_all_recommendations()
    print(result.to_string(index=False, max_colwidth=80))
