"""
SupplySense AI — Streamlit Application
=====================================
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

# --------------------------------------------------
# Auto-create DuckDB if it doesn't exist
# --------------------------------------------------

if not Path(DB_PATH).exists():
    with st.spinner("Creating SupplySense database for the first time..."):
        build_database(overwrite=True)

# --------------------------------------------------
# Streamlit Page Config
# --------------------------------------------------

st.set_page_config(
    page_title="SupplySense AI",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

ACCENT = "#3DDC97"
ACCENT_WARN = "#F2A65A"
ACCENT_ALERT = "#E5484D"
BG = "#0E1117"
PANEL = "#161B22"
TEXT = "#E6E6E6"
MUTED = "#8B949E"

st.markdown(f"""
<style>
.stApp {{
    background-color:{BG};
    color:{TEXT};
}}

section[data-testid="stSidebar"] {{
    background-color:{PANEL};
}}

div[data-testid="stMetric"] {{
    background-color:{PANEL};
    border:1px solid #222;
    border-radius:8px;
    padding:12px;
}}

h1,h2,h3 {{
    color:{TEXT};
}}

.rec-card {{
    background:{PANEL};
    border-left:4px solid {ACCENT};
    border-radius:8px;
    padding:12px;
    margin-bottom:10px;
}}

.rec-card.high {{
    border-left-color:{ACCENT_ALERT};
}}

.rec-card.medium {{
    border-left-color:{ACCENT_WARN};
}}
</style>
""", unsafe_allow_html=True)

PLOTLY_TEMPLATE = go.layout.Template()
PLOTLY_TEMPLATE.layout.paper_bgcolor = PANEL
PLOTLY_TEMPLATE.layout.plot_bgcolor = PANEL
PLOTLY_TEMPLATE.layout.font = dict(color=TEXT)


@st.cache_resource
def get_connection():

    if not Path(DB_PATH).exists():
        build_database(overwrite=True)

    return duckdb.connect(str(DB_PATH), read_only=True)


@st.cache_data(ttl=600)
def q(sql: str):
    return get_connection().execute(sql).fetchdf()