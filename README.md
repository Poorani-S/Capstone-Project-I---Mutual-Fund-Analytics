# 📊 Bluestock Mutual Fund Analytics — Capstone Project I

> **End-to-End Mutual Fund Intelligence Platform**  
> Data Engineering · Risk Analytics · Interactive Dashboard · Automated Reporting
>
> 📖 **[View Comprehensive Technical & Project Documentation](file:///c:/Users/acer/OneDrive/Pictures/Desktop/Capstone%20Project%20I%20-%20Mutual%20Fund%20Analytics/reports/PROJECT_DOCUMENTATION.md)**

---

## 🗂️ Project Structure

```
Capstone Project I - Mutual Fund Analytics/
│
├── 📁 data/
│   ├── raw/                    # Original CSVs (10 datasets)
│   ├── processed/              # Cleaned & standardised CSVs
│   └── db/
│       └── bluestock_mf.db     # SQLite star-schema database
│
├── 📁 charts/                  # All generated charts (PNG + HTML)
│
├── 📁 reports/
│   ├── Bluestock_MF_Final_Report.pdf      # Full analytical report
│   └── Bluestock_MF_Presentation.pptx    # 15-slide presentation
│
├── 📁 notebooks/
│   └── Performance_Analytics.ipynb       # Full Jupyter analysis
│
├── 📁 dashboard/
│   └── app.py                  # Streamlit interactive dashboard
│
├── 📁 scripts/
│   ├── recommender.py          # Risk-based fund recommender CLI
│   ├── generate_pptx.py        # PowerPoint report generator
│   └── generate_pdf.py         # PDF report generator
│
├── 📁 sql/
│   ├── schema.sql              # Star schema CREATE TABLE statements
│   └── queries.sql             # 10 analytical SQL queries
│
├── etl_pipeline.py             # Data cleaning + SQLite ETL
├── run_pipeline.py             # 🚀 Master orchestrator
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

---

## 🚀 Quick Start

### 1. Setup Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Run Full Pipeline
```bash
python run_pipeline.py
```
This runs all 6 phases automatically:
- ✅ ETL: Clean CSVs → Load SQLite
- ✅ Performance Analytics: CAGR / Sharpe / Sortino / Alpha / Beta / Drawdown
- ✅ Advanced Risk: VaR / CVaR / Rolling Sharpe / Cohort / HHI
- ✅ Fund Recommender
- ✅ Report Generation: PPTX + PDF
- ✅ Deliverable Verification

### 3. Launch Interactive Dashboard
```bash
streamlit run dashboard/app.py
```
Open `http://localhost:8501` in your browser.

### 4. Get Fund Recommendations
```bash
python scripts/recommender.py --profile conservative --top_n 5
python scripts/recommender.py --profile moderate
python scripts/recommender.py --profile aggressive --min_cagr 0.12
```

---

## 📊 Datasets

| # | File | Description | Rows |
|---|------|-------------|------|
| 01 | `fund_master.csv` | 40 fund schemes metadata | 40 |
| 02 | `nav_history.csv` | Daily NAV (2022–2026) | ~64,320 |
| 03 | `aum_by_fund_house.csv` | Monthly AUM by AMC | ~100 |
| 04 | `monthly_sip_inflows.csv` | Industry SIP timeseries | ~60 |
| 05 | `category_inflows.csv` | Net flows by category | ~300 |
| 06 | `industry_folio_count.csv` | Folio count growth | ~60 |
| 07 | `scheme_performance.csv` | Pre-computed returns & ER | 40 |
| 08 | `investor_transactions.csv` | Investor SIP/Lumpsum/Redemption | 100,000+ |
| 09 | `portfolio_holdings.csv` | Stock-level sector allocations | ~400 |
| 10 | `benchmark_indices.csv` | Nifty 50/100/Midcap 150 | ~1,600 |

---

## 📐 Analytics Computed

### Performance Metrics
| Metric | Formula |
|--------|---------|
| Daily Return | `NAV_t / NAV_{t-1} − 1` |
| CAGR (1/3/5 yr) | `(NAV_end / NAV_start)^(1/n) − 1` |
| Sharpe Ratio | `(Rp − Rf) / σp × √252`  (Rf = 6.5%) |
| Sortino Ratio | `(Rp − Rf) / σ_downside × √252` |
| Alpha (ann.) | `OLS intercept × 252` |
| Beta | OLS slope vs benchmark |
| Max Drawdown | `min(NAV / cummax(NAV) − 1)` |

### Risk Metrics
| Metric | Description |
|--------|-------------|
| VaR (95%) | 5th percentile of daily returns |
| CVaR (95%) | Mean of returns below VaR |
| Rolling Sharpe | 90-day rolling Sharpe ratio |
| Sector HHI | `Σ(sector_weight²)` |

### Scorecard Weights
| Metric | Weight |
|--------|--------|
| 3-Year CAGR | 30% |
| Sharpe Ratio | 25% |
| Alpha | 20% |
| Expense Ratio (inv.) | 15% |
| Max Drawdown (inv.) | 10% |

---

## 🗃️ Database Schema

```
┌─────────────┐     ┌─────────────────────┐
│  dim_fund   │────▶│  fact_nav           │
│  (PK: amfi) │     │  (amfi, date, nav)  │
└─────────────┘     └─────────────────────┘
      │             ┌─────────────────────┐
      └────────────▶│  fact_transactions  │
                    └─────────────────────┘
┌─────────────┐     ┌─────────────────────┐
│  dim_date   │────▶│  fact_performance   │
│  (PK: date) │     └─────────────────────┘
└─────────────┘     ┌─────────────────────┐
                    │  fact_aum           │
                    └─────────────────────┘
```

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.10+ |
| Data Processing | Pandas, NumPy |
| Statistics | SciPy (OLS regression) |
| Database | SQLite + SQLAlchemy |
| Visualisation | Matplotlib, Seaborn, Plotly |
| Dashboard | Streamlit |
| Reporting | ReportLab (PDF), python-pptx (PPTX) |
| Notebooks | Jupyter / nbformat |

---

## 📑 Key Deliverables

| # | Day | Deliverable |
|---|-----|-------------|
| 1 | Day 1 | EDA + Data Quality Report |
| 2 | Day 2 | SQLite DB + 10 SQL Queries |
| 3 | Day 3–4 | Performance Analytics Notebook |
| 4 | Day 6 | Advanced Risk Analytics + Recommender |
| 5 | Day 5 | Streamlit Interactive Dashboard |
| 6 | Day 7 | Final Report (PDF) + Presentation (PPTX) |

---

## 📬 Contact

**Bluestock Fintech** — Capstone Project I  
*Data: AMFI India | Benchmark: NSE Nifty | Risk-free Rate: 6.5% (RBI Repo Rate Proxy)*
