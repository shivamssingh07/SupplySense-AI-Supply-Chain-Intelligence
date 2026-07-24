<div align="center">

# 📦 SupplySense AI

### Enterprise Supply Chain Intelligence & Decision Optimization Platform

**A production-grade analytics platform that turns raw supply chain data into forecasts, risk scores, and explainable recommendations — built end-to-end with a real ETL pipeline, a validated SQL analytics layer, four trained ML models, an AI recommendation engine, and a live Streamlit application.**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-DuckDB%20Dialect-4479A1?style=for-the-badge&logo=postgresql&logoColor=white)](https://duckdb.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Embedded%20OLAP-FFF000?style=for-the-badge&logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Power BI](https://img.shields.io/badge/Power%20BI-Model%20%2B%20DAX-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![XGBoost](https://img.shields.io/badge/XGBoost-Trained-006ACC?style=for-the-badge)](https://xgboost.readthedocs.io/)
[![LightGBM](https://img.shields.io/badge/LightGBM-Trained-9ACD32?style=for-the-badge)](https://lightgbm.readthedocs.io/)
[![CatBoost](https://img.shields.io/badge/CatBoost-Trained-FFCC00?style=for-the-badge&logo=catboost&logoColor=black)](https://catboost.ai/)
[![Docker](https://img.shields.io/badge/Docker-Written-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/your-username/supplysense-ai?style=for-the-badge&color=gold)](https://github.com/your-username/supplysense-ai/stargazers)

<sub>⭐ GitHub stars badge above is a template — this repository hasn't been published yet, so it will read 0 until the URL is updated after pushing.</sub>

</div>

---

## 📖 Table of Contents

- [Project Overview](#-project-overview)
- [Architecture](#-architecture)
- [Key Features](#-key-features)
- [Project Workflow](#-project-workflow)
- [Folder Structure](#-folder-structure)
- [Tech Stack](#-tech-stack)
- [Dataset](#-dataset)
- [Machine Learning](#-machine-learning)
- [SQL Analytics](#-sql-analytics)
- [Dashboards](#-dashboards)
- [Business Impact](#-business-impact)
- [Installation](#-installation)
- [Usage](#-usage)
- [Project Highlights](#-project-highlights)
- [Honest Limitations](#-honest-limitations)
- [Future Enhancements](#-future-enhancements)
- [License](#-license)
- [Author](#-author)
- [Support](#-support)
- [Star This Repository](#-star-this-repository)

---

## 🧭 Project Overview

### The business problem

Supply chains fail in a small set of recurring, expensive ways: demand forecasts miss
so warehouses over- or under-stock; suppliers slip without warning; shipments arrive
late with no visibility into *why*; and by the time a CXO sees a KPI dashboard, the
underlying problem has already cost money. Most organizations have the raw data
(orders, inventory, shipments, supplier records) but not a validated pipeline that
turns it into a decision.

### How this platform addresses it

SupplySense AI is a working reference implementation of the analytics stack that
addresses exactly that gap:

1. A **validated 28-table relational dataset** (1.76M rows) simulating orders,
   inventory, suppliers, shipments, weather, and logistics costs across a 3-year window.
2. An **ETL layer** that audits every table for duplicates, nulls, and business-rule
   violations before anything downstream trusts it.
3. A **DuckDB analytics warehouse** with 64 validated business SQL queries answering
   real operational questions (OTIF, ABC/XYZ classification, supplier SLA compliance,
   stockout risk, and more).
4. **Four trained ML models** — demand forecasting, delivery delay prediction, supplier
   risk scoring, and stockout risk classification — each evaluated with the right
   metrics for its task and explained with SHAP.
5. An **AI recommendation engine** that turns SQL + ML output into ranked, plain-language,
   explainable actions (not a black box — every recommendation states the number that
   triggered it).
6. A **Streamlit application** and a documented **Power BI model** so the same data
   supports both an interactive app and an executive BI tool.

### Who this is for

- **Data/Analytics Engineers** — reference implementation of a validated ETL → warehouse
  → feature store pipeline with automated integrity checks.
- **Data Scientists / ML Engineers** — a worked example of proper time-based
  train/test splitting, class-imbalance handling, SHAP explainability, and — just as
  importantly — a documented case of catching and fixing feature leakage rather than
  shipping an inflated metric.
- **BI Developers** — a complete star schema and DAX measure library ready to implement.
- **Recruiters / Hiring Managers** — evidence of end-to-end ownership: data modeling,
  SQL, ML, software engineering practices (tests, logging, config management, CI), and
  written communication, all in one reviewable repository.

### Business value & relevance

This is a **portfolio and reference project built on synthetic data** — it does not
claim deployed ROI at a real company. What it demonstrates is the *methodology* real
supply chain analytics teams use to capture that value: OTIF and fill-rate tracking
typically used to reduce stockouts, ABC/XYZ-driven inventory policy used to cut carrying
cost, and supplier risk scoring used to catch disruption before it hits the P&L. See
[Business Impact](#-business-impact) for how these map to real industry use cases
without overstating what this specific codebase has proven in production.

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Source["📁 Data Layer"]
        A[Synthetic Supply Chain Dataset<br/>28 tables · 1.76M rows]
    end

    subgraph ETL["🔧 ETL & Validation"]
        B[Cleaning & Validation<br/>dedup · nulls · business rules]
        C[Referential Integrity<br/>35 FK relationships]
    end

    subgraph Warehouse["🗄️ Analytics Warehouse"]
        D[(DuckDB<br/>28 tables + 5 views)]
        E[SQL Query Catalog<br/>64 validated queries]
    end

    subgraph FeatureLayer["🧮 Feature Engineering"]
        F[feat_demand · feat_supplier<br/>feat_shipment · feat_inventory]
    end

    subgraph ML["🤖 Machine Learning"]
        G[Demand Forecasting]
        H[Delay Prediction]
        I[Supplier Risk]
        J[Stockout Prediction]
        K[SHAP Explainability]
    end

    subgraph Decision["💡 Decision Layer"]
        L[Optimization<br/>EOQ · Safety Stock · ROP]
        M[AI Recommendation Engine<br/>54 explainable actions]
    end

    subgraph Presentation["📊 Presentation Layer"]
        N[Streamlit App<br/>6 live pages]
        O[Power BI<br/>Star schema + DAX]
    end

    subgraph Users["👥 Business Users"]
        P[Ops Managers]
        Q[Procurement Teams]
        R[Supply Chain Executives]
    end

    A --> B --> C --> D
    D --> E
    D --> F
    F --> G & H & I & J
    G & H & I & J --> K
    D --> L
    E & G & H & I & J & L --> M
    D & E --> N
    D & E --> O
    M --> N
    N --> P & Q & R
    O --> P & Q & R
```

---

## ✨ Key Features

Every item below is implemented and verified in this repository — nothing here is aspirational.

<details open>
<summary><strong>📈 Analytics & SQL</strong></summary>

- **64 production SQL queries** across 9 business categories (Inventory, Warehouse,
  Supplier, Demand, Transportation, Procurement, Delivery, Customer, Executive) — all
  executed and validated against the live database by an automated query runner
- **5 reusable analytics views**: shipment performance, order revenue, supplier
  performance, inventory health, and a combined ABC × XYZ product classification
- **ABC/XYZ inventory classification** using Pareto revenue contribution and
  quantile-based demand-variability tercile (not fixed CV thresholds — see
  [ML section](#-machine-learning) for why that distinction matters)
- **OTIF, Perfect Order Rate, Fill Rate, Inventory Turnover** and other standard supply
  chain KPIs, defined as SQL and exposed as Power BI DAX measures

</details>

<details open>
<summary><strong>🤖 Machine Learning</strong></summary>

- **Demand Forecasting** — RandomForest / XGBoost / LightGBM comparison, time-based
  split
- **Delivery Delay Prediction** — RandomForest / XGBoost / LightGBM / CatBoost, class
  imbalance handled, time-based split
- **Supplier Risk Scoring** — same 4-model comparison, quantile-defined risk label
- **Stockout Risk Classification** — same 4-model comparison, with a documented feature
  leakage bug caught and fixed during development
- **SHAP explainability** — TreeExplainer summary plot generated for the best model
  (by F1) on every classification task
- **Full leaderboard published** with real metrics — including one model that honestly
  performs near chance level, reported as-is (see [Machine Learning](#-machine-learning))

</details>

<details open>
<summary><strong>💡 Decision & Optimization</strong></summary>

- **AI Recommendation Engine** — 54 ranked, plain-language recommendations combining
  SQL views, ML outputs, and optimization formulas, each with a `reason` field and a
  `financial_relevance_usd` figure
- **Inventory optimization** — Economic Order Quantity (Wilson formula), safety stock
  (demand + lead-time variability), and reorder point — all hand-verified against
  textbook values in unit tests

</details>

<details open>
<summary><strong>🖥️ Application & BI</strong></summary>

- **Streamlit application** — 6 live pages (Executive Overview, Inventory Intelligence,
  Demand Forecast, Supplier Risk, Delivery & Logistics, AI Recommendation Center), dark
  enterprise theme, every chart backed by a live DuckDB query
- **Power BI model** — complete star schema design and a full DAX measure library
  (executive, OTIF, inventory, supplier, and demand measures), ready for a BI developer
  to implement directly in Power BI Desktop

</details>

<details open>
<summary><strong>⚙️ Engineering Practices</strong></summary>

- **Referential integrity testing** — 35 foreign-key relationships checked automatically,
  0 orphaned rows
- **ETL data quality auditing** — duplicate detection, null auditing, business-rule
  validation, per-table quality scoring
- **14 unit + integration tests** (pytest) — optimization formulas, ETL logic, and
  referential integrity
- **Centralized configuration** (`src/config/settings.py`) and a shared logging module
  — no hardcoded paths or magic numbers scattered through the codebase
- **Single-command pipeline orchestration** (`run_pipeline.py`) — 7 stages, stops on
  first failure
- **Dockerfiles + docker-compose** written for both the pipeline and the app
- **GitHub Actions workflow** written for integrity checks, ETL audit, and test
  execution on every push/PR

</details>

---

## 🔄 Project Workflow

```mermaid
flowchart LR
    A[1. Synthetic Data<br/>28 tables] --> B[2. ETL & Cleaning<br/>dedup/nulls/rules]
    B --> C[3. Referential Integrity<br/>35 FK checks]
    C --> D[4. DuckDB Warehouse<br/>+ 5 analytics views]
    D --> E[5. SQL Analytics<br/>64 queries]
    D --> F[6. Feature Engineering<br/>4 feature tables]
    F --> G[7. ML Training<br/>4 tasks, 15 models]
    G --> H[8. SHAP Explainability]
    E & G --> I[9. AI Recommendations<br/>+ Optimization]
    E & G & I --> J[10. Streamlit App]
    E --> K[10. Power BI Model]
    J & K --> L[11. Business Decisions]
```

Each numbered stage above corresponds to a runnable module — see
[Installation](#-installation) and [Usage](#-usage).

---

## 📁 Folder Structure

```
supplysense-ai/
├── data/raw/                          28 CSV tables (source dataset, not regenerated here)
├── scripts/                           Original data-generation scripts
└── SupplySense-AI/                    ← this platform
    ├── app/
    │   └── main.py                    Streamlit app (6 pages)
    ├── src/
    │   ├── config/
    │   │   └── settings.py            Paths, foreign keys, business rules, constants
    │   ├── utils/
    │   │   └── logger.py              Shared logger factory
    │   ├── etl/
    │   │   └── clean_validate.py      Cleaning, validation, quality scoring
    │   ├── database/
    │   │   ├── integrity.py           35-relationship FK integrity checker
    │   │   ├── load_duckdb.py         CSV → DuckDB loader + 5 analytics views
    │   │   └── query_runner.py        Discovers & executes every .sql query
    │   ├── features/
    │   │   └── build_features.py      Builds 4 ML-ready feature tables
    │   ├── models/
    │   │   ├── train_utils.py         Shared metrics/leaderboard utilities
    │   │   ├── classification_suite.py Shared RF/XGB/LGBM/CatBoost trainer + SHAP
    │   │   ├── demand_forecasting.py
    │   │   ├── delay_prediction.py
    │   │   ├── supplier_risk.py
    │   │   └── stockout_prediction.py
    │   ├── recommendations/
    │   │   └── engine.py              AI recommendation engine
    │   └── optimization/
    │       └── inventory_optimization.py  EOQ / safety stock / reorder point
    ├── sql/queries/                    64 queries across 9 category folders
    │   ├── inventory/  warehouse/  supplier/  demand/  transportation/
    │   └── procurement/  delivery/  customer/  executive/
    ├── database/                       DuckDB file (built by the pipeline, gitignored)
    ├── models/trained/                 Trained model artifacts (gitignored)
    ├── reports/                        Quality / integrity / SQL / ML reports (gitignored)
    ├── dashboards/powerbi/             Power BI model documented in PROJECT_DOCUMENTATION.md
    ├── tests/                          14 unit + integration tests
    │   ├── test_optimization.py
    │   ├── test_etl.py
    │   └── test_integrity.py
    ├── docker/
    │   ├── Dockerfile.pipeline
    │   ├── Dockerfile.app
    │   └── docker-compose.yml
    ├── .github/workflows/
    │   └── validate.yml                CI: integrity → ETL audit → DB build → SQL → tests
    ├── requirements.txt
    ├── run_pipeline.py                 Single entry point — 7 pipeline stages
    └── .gitignore
```

---

## 🛠️ Tech Stack

<div align="center">

| Category | Technologies |
|---|---|
| **Language** | ![Python](https://img.shields.io/badge/-Python%203.11-3776AB?style=flat-square&logo=python&logoColor=white) |
| **Data Processing** | ![Pandas](https://img.shields.io/badge/-Pandas-150458?style=flat-square&logo=pandas&logoColor=white) ![NumPy](https://img.shields.io/badge/-NumPy-013243?style=flat-square&logo=numpy&logoColor=white) |
| **Database / SQL** | ![DuckDB](https://img.shields.io/badge/-DuckDB-FFF000?style=flat-square&logo=duckdb&logoColor=black) |
| **Machine Learning** | ![scikit-learn](https://img.shields.io/badge/-scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white) ![XGBoost](https://img.shields.io/badge/-XGBoost-006ACC?style=flat-square) ![LightGBM](https://img.shields.io/badge/-LightGBM-9ACD32?style=flat-square) ![CatBoost](https://img.shields.io/badge/-CatBoost-FFCC00?style=flat-square&logo=catboost&logoColor=black) |
| **Explainability** | ![SHAP](https://img.shields.io/badge/-SHAP-8A2BE2?style=flat-square) |
| **Model Persistence** | ![Joblib](https://img.shields.io/badge/-Joblib-4B8BBE?style=flat-square) |
| **Visualization** | ![Plotly](https://img.shields.io/badge/-Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white) ![Matplotlib](https://img.shields.io/badge/-Matplotlib-11557C?style=flat-square) |
| **Application** | ![Streamlit](https://img.shields.io/badge/-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white) |
| **BI** | ![Power BI](https://img.shields.io/badge/-Power%20BI-F2C811?style=flat-square&logo=powerbi&logoColor=black) |
| **Testing** | ![pytest](https://img.shields.io/badge/-pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white) |
| **Containerization** | ![Docker](https://img.shields.io/badge/-Docker-2496ED?style=flat-square&logo=docker&logoColor=white) |
| **CI/CD** | ![GitHub Actions](https://img.shields.io/badge/-GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white) |

</div>

Exact versions are pinned in [`requirements.txt`](SupplySense-AI/requirements.txt).

---

## 🗃️ Dataset

The platform runs on an existing **synthetic, relationally-consistent supply chain
dataset** (not regenerated by this codebase — this repo builds the platform *on top of*
that data).

| Metric | Value |
|---|---|
| Total tables | **28** |
| Total rows | **1,763,348** |
| Foreign-key relationships | **35** (100% validated, 0 orphaned rows) |
| Time span | 2023-01-01 → 2025-12-31 (3 years) |
| Dimension tables | 10 (countries, regions, warehouses, suppliers, products, customers, employees, carriers, vehicles, holiday_calendar) |
| Time-series tables | 3 (weather_daily, fuel_prices_daily, demand_history) |
| Fact / transactional tables | 15 (orders, order_items, shipments, deliveries, purchase_orders, inventory, inventory_transactions, returns, risk_events, and others) |
| Data quality (last audit) | **1.0 / 1.0** average quality score — 0 duplicates, 0 nulls, 0 business-rule violations across all 28 tables |

**Entity relationships** follow a star-like operational model: dimension tables
(products, suppliers, warehouses, customers, etc.) feed transactional fact tables
(orders, shipments, purchase orders, inventory transactions). Every foreign key is
validated by `src/database/integrity.py` on every pipeline run.

---

## 🤖 Machine Learning

Four models are trained and evaluated, each against the metric appropriate to its task.
Full leaderboard: [`reports/ml_leaderboard.csv`](SupplySense-AI/reports/ml_leaderboard.csv)
(generated by the pipeline).

### Why these four, and why these algorithms

RandomForest, XGBoost, LightGBM, and CatBoost were compared on identical
train/test splits for a fair, evidence-based "best model" choice per task rather than
picking an algorithm by default preference — tree ensembles were chosen across the
board because they handle the mixed categorical/numeric feature sets here natively and
remain interpretable via SHAP, which matters for a supply chain tool that has to
justify its recommendations to a human decision-maker.

### Evaluation strategy

- **Time-based split** (train ≤ 2024, test = 2025) for genuinely temporal targets —
  demand and shipments — to avoid leaking future information into training.
- **Stratified random split (80/20)** where no real time series exists — supplier risk
  (150 suppliers, a cross-section) and inventory stockout status (a point-in-time
  snapshot).
- **Class imbalance handling** via `class_weight="balanced"` / `scale_pos_weight` on all
  classification tasks.

### Results

**Demand Forecasting** (regression, MAE/RMSE/MAPE, test = 2025, n=43,200)

| Model | MAE | RMSE | MAPE |
|---|---:|---:|---:|
| **XGBoost** ⭐ best by MAPE | 30.02 | 230.83 | **12.76%** |
| RandomForest | 28.72 | 162.77 | 13.10% |
| LightGBM | 31.59 | 233.47 | 13.61% |

**Delivery Delay Prediction** (classification, test = 2025 shipments, n=45,119, ~17% positive)

| Model | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|
| **CatBoost** ⭐ best by F1 | 0.257 | 0.687 | **0.374** | 0.694 |
| RandomForest | 0.262 | 0.658 | 0.375 | 0.693 |
| LightGBM | 0.260 | 0.637 | 0.370 | 0.688 |
| XGBoost | 0.257 | 0.646 | 0.368 | 0.687 |

**Supplier Risk Scoring** (classification, 80/20 split, n_test=30 — small sample, see caveat below)

| Model | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|
| **XGBoost** ⭐ best by ROC-AUC | 0.778 | 0.700 | 0.737 | **0.935** |
| RandomForest / LightGBM / CatBoost | 0.778 | 0.700 | 0.737 | 0.89 – 0.93 |

> ⚠️ Only 150 suppliers exist, so the test set is 30 rows — all four algorithms landing
> on identical Precision/Recall is expected at this sample size, not a sign every model
> is unusually strong. Directional result, not a production-grade benchmark.

**Stockout Risk Classification** (classification, 80/20 split, n_test=5,600, ~1.6% positive)

| Model | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|
| **CatBoost** ⭐ best by F1 | 0.016 | 0.355 | **0.031** | 0.494 |
| LightGBM | 0.015 | 0.247 | 0.029 | 0.484 |
| XGBoost | 0.015 | 0.237 | 0.028 | 0.460 |
| RandomForest | 0.013 | 0.151 | 0.024 | 0.460 |

> ⚠️ **This near-random result is reported honestly, not hidden.** An earlier version
> of this model scored ROC-AUC 0.996 by including `on_hand_units` and
> `reorder_point_units` as features — but the target label is computed *directly* from
> those columns, so the model was just re-deriving a SQL rule, not predicting anything.
> Those features were removed. What remains (demand behavior, ABC/XYZ class) turns out
> to carry no real predictive signal for current stock status in this dataset — a
> genuine data-generation limitation, documented rather than papered over with the
> inflated number.

### Explainability

**SHAP TreeExplainer** summary plots are generated for the best model (by F1) on every
classification task, saved to `reports/ml_results/*__shap_summary.png`.

---

## 🗂️ SQL Analytics

**64 business queries** across 9 categories, all validated to execute successfully
against the live 1.76M-row database by an automated query runner
(`src/database/query_runner.py`).

| Category | File | Query Count | Examples |
|---|---|---:|---|
| Executive | `executive_kpis.sql` | 5 | Network KPI summary, revenue vs. logistics cost trend, YoY comparison |
| Inventory | `inventory_kpis.sql` | 10 | ABC/XYZ matrix, days of supply, stockout incidence, inventory turnover |
| Supplier | `supplier_kpis.sql` | 8 | Supplier scorecard, SLA compliance gap, risk exposure ranking |
| Warehouse | `warehouse_kpis.sql` | 6 | Utilization %, productivity, capacity headroom |
| Demand | `demand_kpis.sql` | 8 | Monthly trend, seasonality index, top/bottom SKUs |
| Delivery | `delivery_kpis.sql` | 7 | OTIF rate, Perfect Order Rate, return-reason breakdown |
| Transportation | `transportation_kpis.sql` | 8 | Carrier cost/speed tradeoff, weather-attributable delay rate |
| Procurement | `procurement_kpis.sql` | 6 | PO cycle time, cost variance vs. contract |
| Customer | `customer_kpis.sql` | 6 | Lifetime value, order frequency, segment behavior |

> 📌 **Note on scope:** the catalog contains 64 queries, not 100+. Every one is a
> distinct, verified business question rather than a padded near-duplicate — a
> deliberate quality-over-count tradeoff documented in full in
> `PROJECT_DOCUMENTATION.md`.

---

## 📊 Dashboards

### Streamlit application (6 live pages, implemented)

| Page | What it shows |
|---|---|
| **Executive Overview** | Revenue, OTIF, supplier reliability, and at-risk SKU KPI cards; monthly revenue and OTIF trend lines; revenue by category |
| **Inventory Intelligence** | ABC × XYZ heatmap matrix, inventory value by category, live reorder queue with CSV export |
| **Demand Forecast** | Category demand trend lines, demand-forecasting model leaderboard |
| **Supplier Risk** | Top-20 risk exposure chart, full supplier scorecard, supplier-risk model leaderboard |
| **Delivery & Logistics** | Carrier on-time % comparison, delay-reason breakdown, full carrier scorecard |
| **AI Recommendation Center** | Filterable, explainable recommendation feed (54 recommendations, category/priority filters) |

```
images/dashboard1.png   ← Executive Overview screenshot placeholder
images/dashboard2.png   ← Inventory Intelligence screenshot placeholder
images/dashboard3.png   ← AI Recommendation Center screenshot placeholder
```

### Power BI (model + DAX documented, `.pbix` not built)

A complete star schema (fact/dimension design) and a full DAX measure library —
executive, OTIF/delivery, inventory, supplier, and demand measures — are documented in
`PROJECT_DOCUMENTATION.md`, ready for direct implementation in Power BI Desktop. The
`.pbix` binary itself was not produced: Power BI Desktop is Windows-only GUI software
with no headless build path, so this remains a documented handoff spec rather than a
shipped file. See [Honest Limitations](#-honest-limitations).

---

## 💼 Business Impact

This is a **portfolio project on synthetic data** — the section below maps its
methodology to how real organizations use these techniques, without claiming this
specific codebase has been deployed at any of them.

| Organization type | How this class of platform is typically used |
|---|---|
| **Large e-commerce / retail** (Amazon, Flipkart, Walmart, Target) | OTIF and fill-rate tracking to reduce stockouts at scale; ABC/XYZ-driven inventory policy to cut carrying cost on long-tail SKUs |
| **Retail conglomerates** (Reliance Retail) | Multi-warehouse utilization and demand-forecasting rollups across a large regional footprint |
| **Consulting / SI firms** (Deloitte, Accenture, TCS, Infosys, Capgemini) | Reference architecture for client engagements — this repo's ETL → warehouse → ML → BI pattern mirrors a typical supply chain analytics engagement deliverable |

The value drivers this platform demonstrates — fewer stockouts, faster identification
of underperforming suppliers, explainable rather than black-box recommendations — are
the same ones cited industry-wide for this category of tooling. No ROI percentage is
claimed here because none has been measured against a real deployment.

---

## ⚙️ Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/supplysense-ai.git
cd supplysense-ai/SupplySense-AI

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the full pipeline (integrity → ETL → DuckDB → SQL validation → features → ML → recommendations)
python run_pipeline.py

# 5. (Optional) Skip model training for a fast iteration cycle
python run_pipeline.py --skip-ml

# 6. Launch the Streamlit app
streamlit run app/main.py

# 7. Run tests
python -m pytest tests/ -v

# 8. Docker (written, not build-verified in the original development environment — see Honest Limitations)
docker compose -f docker/docker-compose.yml up --build
```

> **Prerequisite:** `data/raw/*.csv` (the 28-table dataset) must be present one
> directory above `SupplySense-AI/` — this platform builds on that existing data and
> does not regenerate it.

---

## 📘 Usage

| Module | Command | What it does |
|---|---|---|
| Referential integrity check | `python -m src.database.integrity` | Validates all 35 FK relationships |
| ETL quality audit | `python -m src.etl.clean_validate` | Duplicate/null/business-rule audit, writes `reports/data_quality_report.csv` |
| Build DuckDB warehouse | `python -m src.database.load_duckdb` | Loads all 28 tables + builds 5 analytics views |
| Validate SQL catalog | `python -m src.database.query_runner` | Executes all 64 queries, writes a pass/fail report |
| Build features | `python -m src.features.build_features` | Builds the 4 ML feature tables |
| Train a specific model | `python -m src.models.demand_forecasting` (or `delay_prediction`, `supplier_risk`, `stockout_prediction`) | Trains + evaluates that task's model comparison |
| Generate recommendations | `python -m src.recommendations.engine` | Produces `reports/ai_recommendations.json` |
| Run everything | `python run_pipeline.py` | All of the above, in dependency order |
| Launch the app | `streamlit run app/main.py` | Starts the 6-page Streamlit application |

---

## 🌟 Project Highlights

*(Recruiter-focused summary of what this repository demonstrates)*

- Designed and validated a **28-table, 1.76M-row relational data model** with 100%
  passing referential integrity across 35 foreign-key relationships
- Built a **modular, testable ETL pipeline** (config-driven, logged, unit-tested) rather
  than a single monolithic script
- Wrote and **validated 64 production SQL queries** against a live DuckDB warehouse,
  covering inventory, supplier, demand, logistics, procurement, and executive KPIs
- Trained and compared **4 ML models across 4 algorithms** (RandomForest, XGBoost,
  LightGBM, CatBoost) with task-appropriate evaluation (time-based splits, class
  imbalance handling, SHAP explainability)
- **Identified and fixed two real bugs during development** — a SQL cross-join that
  silently inflated a KPI past 100%, and a classification label with zero
  discriminative power — both documented rather than shipped silently
- **Reported a near-random model result honestly** instead of leaving in a leaked,
  inflated metric — a concrete demonstration of ML evaluation rigor over vanity metrics
- Built an **explainable AI recommendation engine** that grounds every suggested action
  in the specific number that triggered it
- Delivered a **working Streamlit application** and a **complete Power BI DAX/schema
  specification**, plus Docker and CI/CD scaffolding, in a single coherent repository

---

## 🔍 Honest Limitations

In the spirit of the engineering rigor demonstrated throughout this project, here is
what is **not** fully complete:

| Item | Status |
|---|---|
| Power BI `.pbix` file | Model + full DAX library documented; binary file not built (requires Power BI Desktop, Windows-only) |
| Docker images | Dockerfiles written, referencing verified commands; not build-tested (no Docker daemon in the original development environment) |
| GitHub Actions CI | Workflow YAML written, using verified commands; not execution-tested on live GitHub infrastructure |
| Prophet / LSTM forecasting | Not implemented — demand forecasting compares RandomForest/XGBoost/LightGBM only; Prophet requires a compiler toolchain unavailable in the build environment |
| Warehouse Capacity & Transportation Cost prediction models | Not built — deprioritized in favor of validating four tasks properly rather than six superficially |
| True forward-looking stockout forecasting | Not possible with the current data — inventory is a point-in-time snapshot, not a daily time series; the stockout model classifies current status only, and does so with near-random accuracy (see [Machine Learning](#-machine-learning)) |
| Screenshots | `images/dashboard*.png` are placeholders — no screenshots have been captured yet |

---

## 🚀 Future Enhancements

- [ ] **GenAI / LLM layer** — natural-language querying over the SQL warehouse; LLM-generated narrative summaries of the Executive Overview
- [ ] **Cloud deployment** — Azure (Data Factory + Synapse) or AWS (Glue + Redshift) equivalents of the current local pipeline
- [ ] **Streaming ingestion** — Kafka for real-time order/shipment events instead of batch CSV
- [ ] **Orchestration** — Apache Airflow DAG replacing the current sequential `run_pipeline.py`
- [ ] **Real ERP/SAP integration** — connectors replacing the synthetic dataset with live source systems
- [ ] **IoT real-time streaming** — live warehouse sensor and GPS feeds instead of the current batch snapshot tables
- [ ] **Digital twin simulation** — scenario testing (e.g. "what if this supplier's lead time doubles?") against the existing optimization module
- [ ] Prophet and LSTM baselines for demand forecasting, and Warehouse Capacity / Transportation Cost prediction models
- [ ] Docker build verification and GitHub Actions execution on a live repository

---

## 📄 License

Licensed under the **MIT License**. See [`LICENSE`](LICENSE) for details.

---

## 👤 Author

**Shivam Singh**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Add%20your%20link-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](#)
[![GitHub](https://img.shields.io/badge/GitHub-Add%20your%20link-181717?style=flat-square&logo=github&logoColor=white)](#)
[![Portfolio](https://img.shields.io/badge/Portfolio-Add%20your%20link-000000?style=flat-square&logo=vercel&logoColor=white)](#)
[![Email](https://img.shields.io/badge/Email-Add%20your%20address-D14836?style=flat-square&logo=gmail&logoColor=white)](#)

<sub>Placeholders above — replace with real profile links.</sub>

---

## 🤝 Support

Contributions, issues, and feature requests are welcome.

- 🐛 Found a bug? Open an [issue](../../issues)
- 💡 Have an idea? Start a [discussion](../../discussions)
- 🔧 Want to contribute? Fork the repo, create a feature branch, and open a pull request
- 📖 Read `PROJECT_DOCUMENTATION.md` first — it's the single source of truth for
  architecture, data model, and current build status

---

<div align="center">

## ⭐ Star This Repository

If this project was useful as a reference for supply chain analytics, ETL pipeline
design, or ML evaluation practice, consider starring it — it helps others find it too.

**Built with rigor. Documented with honesty. No fabricated metrics.**

</div>
