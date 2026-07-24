"""
SupplySense AI — Streamlit Application
========================================
6 real, data-backed pages (not placeholders): Executive Overview, Inventory
Intelligence, Demand Forecast, Supplier Risk, Delivery & Logistics, and the
AI Recommendation Center. Every number on screen is read live from the
DuckDB database built by src/database/load_duckdb.py — nothing here is
hardcoded or mocked.

Run:  streamlit run app/main.py   (from the SupplySense-AI/ root)
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import duckdb
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from src.config.settings import DB_PATH, REPORTS_DIR
from src.database.load_duckdb import build_database

if not Path(DB_PATH).exists():
    build_database()
from pathlib import Path

if not Path(DB_PATH).exists():
    st.info("Building SupplySense database... Please wait.")
    build_pipeline()
# ---------------------------------------------------------------------------
# Page config + dark enterprise theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SupplySense AI",
    page_icon="\U0001F4E6",
    layout="wide",
    initial_sidebar_state="expanded",
)

ACCENT = "#3DDC97"        # signal-green accent — success/positive/action
ACCENT_WARN = "#F2A65A"   # amber — medium priority
ACCENT_ALERT = "#E5484D"  # red — high priority / risk
BG = "#0E1117"
PANEL = "#161B22"
TEXT = "#E6E6E6"
MUTED = "#8B949E"

st.markdown(f"""
<style>
    .stApp {{ background-color: {BG}; color: {TEXT}; }}
    section[data-testid="stSidebar"] {{ background-color: {PANEL}; border-right: 1px solid #21262D; }}
    div[data-testid="stMetric"] {{
        background-color: {PANEL}; border: 1px solid #21262D; border-radius: 8px;
        padding: 14px 16px;
    }}
    div[data-testid="stMetricLabel"] {{ color: {MUTED}; }}
    h1, h2, h3 {{ color: {TEXT}; font-weight: 600; }}
    .rec-card {{
        background-color: {PANEL}; border-left: 4px solid {ACCENT}; border-radius: 6px;
        padding: 12px 16px; margin-bottom: 10px;
    }}
    .rec-card.high {{ border-left-color: {ACCENT_ALERT}; }}
    .rec-card.medium {{ border-left-color: {ACCENT_WARN}; }}
    .rec-title {{ font-weight: 600; color: {TEXT}; margin-bottom: 4px; }}
    .rec-reason {{ color: {MUTED}; font-size: 0.9em; }}
</style>
""", unsafe_allow_html=True)

PLOTLY_TEMPLATE = go.layout.Template()
PLOTLY_TEMPLATE.layout.paper_bgcolor = PANEL
PLOTLY_TEMPLATE.layout.plot_bgcolor = PANEL
PLOTLY_TEMPLATE.layout.font = dict(color=TEXT)


@st.cache_resource
def get_connection():
    return duckdb.connect(str(DB_PATH), read_only=True)


@st.cache_data(ttl=600)
def q(sql: str) -> pd.DataFrame:
    return get_connection().execute(sql).fetchdf()


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.title("\U0001F4E6 SupplySense AI")
st.sidebar.caption("Enterprise Supply Chain Intelligence Platform")
page = st.sidebar.radio("Navigate", [
    "Executive Overview",
    "Inventory Intelligence",
    "Demand Forecast",
    "Supplier Risk",
    "Delivery & Logistics",
    "AI Recommendation Center",
])
st.sidebar.divider()
st.sidebar.caption("Data source: DuckDB warehouse built from 28 tables, 1.76M rows. "
                    "All figures below are live queries, not static mockups.")


# ---------------------------------------------------------------------------
# PAGE: Executive Overview
# ---------------------------------------------------------------------------
def page_executive():
    st.title("Executive Overview")
    st.caption("Network-wide KPIs — single source of truth for leadership")

    kpi = q("""
        SELECT
            (SELECT COUNT(*) FROM orders) AS total_orders,
            (SELECT ROUND(SUM(line_total), 0) FROM order_items) AS total_revenue,
            (SELECT ROUND(100.0 * SUM(CASE WHEN on_time_flag THEN 1 ELSE 0 END) / COUNT(*), 1)
               FROM deliveries) AS otif_pct,
            (SELECT ROUND(AVG(reliability_score) * 100, 1) FROM suppliers) AS avg_supplier_reliability,
            (SELECT COUNT(*) FROM vw_inventory_health WHERE below_safety_stock_flag = 1) AS skus_at_risk,
            (SELECT ROUND(SUM(total_cost_usd), 0) FROM logistics_costs) AS total_logistics_cost
    """).iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Revenue", f"${kpi.total_revenue/1e6:.2f}M")
    c2.metric("Network OTIF", f"{kpi.otif_pct:.1f}%")
    c3.metric("Avg Supplier Reliability", f"{kpi.avg_supplier_reliability:.1f}%")
    c4.metric("SKUs Below Safety Stock", f"{int(kpi.skus_at_risk):,}", delta_color="inverse")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Monthly Revenue Trend")
        rev = q("""
            SELECT SUBSTR(CAST(o.order_date AS VARCHAR),1,7) AS month, SUM(oi.line_total) AS revenue
            FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
            GROUP BY month ORDER BY month
        """)
        fig = px.line(rev, x="month", y="revenue", template=PLOTLY_TEMPLATE)
        fig.update_traces(line_color=ACCENT)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("OTIF Trend by Month")
        otif = q("""
            SELECT SUBSTR(CAST(s.ship_date AS VARCHAR),1,7) AS month,
                   ROUND(100.0*SUM(CASE WHEN d.on_time_flag THEN 1 ELSE 0 END)/COUNT(*),1) AS otif_pct
            FROM shipments s JOIN deliveries d ON d.shipment_id = s.shipment_id
            GROUP BY month ORDER BY month
        """)
        fig = px.line(otif, x="month", y="otif_pct", template=PLOTLY_TEMPLATE)
        fig.update_traces(line_color=ACCENT_WARN)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Revenue by Category")
    cat = q("""
        SELECT p.category, SUM(oi.line_total) AS revenue
        FROM order_items oi JOIN products p ON p.product_id = oi.product_id
        GROUP BY p.category ORDER BY revenue DESC
    """)
    fig = px.bar(cat, x="category", y="revenue", template=PLOTLY_TEMPLATE, color_discrete_sequence=[ACCENT])
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# PAGE: Inventory Intelligence
# ---------------------------------------------------------------------------
def page_inventory():
    st.title("Inventory Intelligence")
    st.caption("ABC/XYZ classification, stockout risk, and reorder queue")

    abc = q("SELECT abc_class, xyz_class, COUNT(*) AS n FROM vw_product_abc_xyz GROUP BY 1,2")
    pivot = abc.pivot(index="abc_class", columns="xyz_class", values="n").fillna(0)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("ABC x XYZ Matrix (SKU count)")
        fig = px.imshow(pivot, text_auto=True, color_continuous_scale="Greens", template=PLOTLY_TEMPLATE)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.subheader("Inventory Value by Category")
        val = q("SELECT category, SUM(inventory_value_usd) AS value FROM vw_inventory_health GROUP BY category ORDER BY value DESC")
        fig = px.bar(val, x="value", y="category", orientation="h", template=PLOTLY_TEMPLATE,
                     color_discrete_sequence=[ACCENT])
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Reorder Queue — SKUs at or below safety stock")
    risk = q("""
        SELECT warehouse_name, product_id, category, abc_class,
               on_hand_units, safety_stock_units, reorder_point_units, days_of_supply
        FROM vw_inventory_health WHERE below_safety_stock_flag = 1
        ORDER BY days_of_supply ASC NULLS LAST LIMIT 100
    """)
    st.dataframe(risk, use_container_width=True, height=350)
    st.download_button("Download CSV", risk.to_csv(index=False), "reorder_queue.csv", "text/csv")


# ---------------------------------------------------------------------------
# PAGE: Demand Forecast
# ---------------------------------------------------------------------------
def page_demand():
    st.title("Demand Forecast")
    st.caption("Historical demand trend and model performance (see reports/ml_leaderboard.csv)")

    trend = q("""
        SELECT dh.month, p.category, SUM(dh.demand_units) AS demand
        FROM demand_history dh JOIN products p ON p.product_id = dh.product_id
        GROUP BY dh.month, p.category ORDER BY dh.month
    """)
    fig = px.line(trend, x="month", y="demand", color="category", template=PLOTLY_TEMPLATE)
    st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Model Leaderboard — Demand Forecasting")
    lb_path = Path(REPORTS_DIR) / "ml_leaderboard.csv"
    if lb_path.exists():
        lb = pd.read_csv(lb_path)
        lb = lb[lb["task"] == "demand_forecasting"][["model", "MAE", "RMSE", "MAPE"]]
        st.dataframe(lb, use_container_width=True)
        st.caption("Time-based split: trained on 2023–2024, evaluated on 2025 (no future leakage).")
    else:
        st.info("Run `python run_pipeline.py` to train models and populate this leaderboard.")


# ---------------------------------------------------------------------------
# PAGE: Supplier Risk
# ---------------------------------------------------------------------------
def page_supplier():
    st.title("Supplier Risk")
    st.caption("Scorecards, SLA compliance, and risk exposure")

    sup = q("""
        SELECT supplier_name, risk_tier, reliability_score, delay_rate_pct,
               risk_event_count, total_risk_financial_impact
        FROM vw_supplier_performance ORDER BY total_risk_financial_impact DESC LIMIT 20
    """)
    fig = px.bar(sup, x="supplier_name", y="total_risk_financial_impact", color="risk_tier",
                 template=PLOTLY_TEMPLATE,
                 color_discrete_map={"Low": ACCENT, "Medium": ACCENT_WARN, "High": ACCENT_ALERT})
    fig.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Full Supplier Scorecard")
    st.dataframe(sup, use_container_width=True, height=350)

    lb_path = Path(REPORTS_DIR) / "ml_leaderboard.csv"
    if lb_path.exists():
        lb = pd.read_csv(lb_path)
        lb = lb[lb["task"] == "supplier_risk"][["model", "Precision", "Recall", "F1", "ROC_AUC"]]
        st.subheader("Supplier Risk Classifier Leaderboard")
        st.dataframe(lb, use_container_width=True)


# ---------------------------------------------------------------------------
# PAGE: Delivery & Logistics
# ---------------------------------------------------------------------------
def page_delivery():
    st.title("Delivery & Logistics")
    st.caption("Carrier performance, delay reasons, and cost efficiency")

    carrier = q("""
        SELECT carrier_name, carrier_mode, COUNT(*) AS shipments,
               ROUND(100.0*AVG(CASE WHEN on_time_flag THEN 1 ELSE 0 END),1) AS on_time_pct,
               ROUND(AVG(total_cost_usd),2) AS avg_cost
        FROM vw_shipment_performance WHERE delivery_status IS NOT NULL
        GROUP BY carrier_name, carrier_mode ORDER BY on_time_pct DESC
    """)
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Carrier On-Time %")
        fig = px.bar(carrier.head(15), x="carrier_name", y="on_time_pct", template=PLOTLY_TEMPLATE,
                     color_discrete_sequence=[ACCENT])
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.subheader("Delay Reason Breakdown")
        reasons = q("SELECT delay_reason, COUNT(*) AS n FROM delay_events GROUP BY delay_reason ORDER BY n DESC")
        fig = px.pie(reasons, names="delay_reason", values="n", template=PLOTLY_TEMPLATE,
                     color_discrete_sequence=px.colors.sequential.Greens_r)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Carrier Scorecard")
    st.dataframe(carrier, use_container_width=True, height=300)


# ---------------------------------------------------------------------------
# PAGE: AI Recommendation Center
# ---------------------------------------------------------------------------
def page_recommendations():
    st.title("AI Recommendation Center")
    st.caption("Explainable, ranked actions generated from SQL + ML + optimization outputs")

    rec_path = Path(REPORTS_DIR) / "ai_recommendations.json"

    st.write("REPORTS_DIR:", REPORTS_DIR)
    st.write("Current Directory:", Path.cwd())
    st.write("Recommendation Path:", rec_path)
    st.write("Exists:", rec_path.exists())

    if not rec_path.exists():
        st.warning("No recommendations found. Run `python -m src.recommendations.engine` first.")
        return

    df = pd.read_json(rec_path)
    col1, col2 = st.columns([1, 3])
    with col1:
        category_filter = st.multiselect("Category", df["category"].unique().tolist(),
                                          default=df["category"].unique().tolist())
        priority_filter = st.multiselect("Priority", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])

    filtered = df[df["category"].isin(category_filter) & df["priority"].isin(priority_filter)]

    with col2:
        st.metric("Total Recommendations", len(filtered))

    for _, r in filtered.iterrows():
        css_class = "high" if r["priority"] == "High" else ("medium" if r["priority"] == "Medium" else "")
        fin = f" | ${r['financial_relevance_usd']:,.0f} at stake" if r["financial_relevance_usd"] else ""
        st.markdown(f"""
        <div class="rec-card {css_class}">
            <div class="rec-title">[{r['priority']}] {r['action']} — {r['entity']}{fin}</div>
            <div class="rec-reason">{r['reason']}</div>
        </div>
        """, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
PAGES = {
    "Executive Overview": page_executive,
    "Inventory Intelligence": page_inventory,
    "Demand Forecast": page_demand,
    "Supplier Risk": page_supplier,
    "Delivery & Logistics": page_delivery,
    "AI Recommendation Center": page_recommendations,
}
PAGES[page]()
