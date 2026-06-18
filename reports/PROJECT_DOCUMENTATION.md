# Bluestock Mutual Fund Analytics — Comprehensive Project Documentation

## 1. Executive Summary
The **Bluestock Mutual Fund Analytics** platform is an end-to-end quantitative intelligence system designed to ingest, clean, analyse, and visualise mutual fund performance and investor transaction data. Processing daily Net Asset Value (NAV) histories for 40 schemes across 2022–2026, monthly Assets Under Management (AUM), benchmark indices, and over 100,000 transaction records, the platform calculates advanced performance risk metrics (CAGR, Sharpe, Sortino, Alpha, Beta, Drawdown, VaR, CVaR, Rolling Sharpe, and Sector concentration). 

The platform consists of a robust Python ETL pipeline, an SQLite star-schema database, an command-line fund recommender system, a 4-tab interactive Streamlit dashboard, and automated ReportLab PDF/PowerPoint report generators.

---

## 2. Project Architecture & Pipeline Design

The system is designed with a modular, decoupling-of-concerns architecture. A master orchestrator manages the phases sequentially, ensuring data consistency and automation.

```mermaid
graph TD
    A[Raw Data / CSVs] --> B[ETL Pipeline etl_pipeline.py]
    B --> C[SQLite Database bluestock_mf.db]
    B --> D[Clean CSVs / processed]
    C --> E[Performance Analytics]
    C --> F[Advanced Analytics & Cohorts]
    E --> G[fund_scorecard.csv]
    F --> H[cohort_analysis.csv / var_cvar_report.csv]
    G --> I[Streamlit Dashboard app.py]
    H --> I
    G --> J[Report Generators PDF/PPTX]
    H --> J
    I --> K[End User Visualisation]
    J --> L[Final Report & Presentation]
```

### Key Components:
1. **`etl_pipeline.py`**: Handles initial cleaning, schema mapping, typecast parsing, forward-filling missing daily NAV records, and loading data into the SQLite database.
2. **`run_pipeline.py`**: The master orchestrator controlling the execution of the ETL, analytics calculations, recommender runs, and document exports.
3. **`dashboard/app.py`**: The Streamlit interface allowing users to filter, slice, and compare funds against indices.
4. **`scripts/generate_pdf.py` & `generate_pptx.py`**: Programmatically build high-fidelity PDF reports and PowerPoint presentations.

---

## 3. Data Dictionary

### SQLite Star-Schema Structure
The database is structured as a Star Schema centered around daily NAVs and investor transactions, optimized for rapid aggregations.

#### 1. `dim_fund` (Fund Dimension Table)
| Column Name | Data Type | Key / Constraint | Description |
|-------------|-----------|------------------|-------------|
| `amfi_code` | VARCHAR(10) | Primary Key | Unique AMFI code identifying the scheme |
| `fund_house` | VARCHAR(100) | | Asset Management Company (AMC) name |
| `scheme_name`| VARCHAR(255) | | Full mutual fund scheme name |
| `category` | VARCHAR(50) | | Major category (e.g., Equity, Debt) |
| `sub_category`| VARCHAR(50) | | Sub-category (e.g., Large Cap, Liquid) |
| `plan` | VARCHAR(50) | | Plan type (Regular, Direct) |
| `launch_date`| DATE | | Scheme launch/inception date |
| `benchmark` | VARCHAR(100) | | Benchmark index (e.g., Nifty 50) |
| `expense_ratio_pct`| FLOAT | | Expense Ratio (annualised %) |
| `exit_load_pct` | FLOAT | | Exit load fee percentage |
| `min_sip_amount`| FLOAT | | Minimum monthly SIP amount |
| `min_lumpsum_amount`| FLOAT | | Minimum lumpsum purchase amount |
| `fund_manager` | VARCHAR(100) | | Name of the primary fund manager |
| `risk_category` | VARCHAR(50) | | SEBI risk category rating (e.g., Very High) |

#### 2. `fact_nav` (Daily NAV Fact Table)
| Column Name | Data Type | Key / Constraint | Description |
|-------------|-----------|------------------|-------------|
| `amfi_code` | VARCHAR(10) | Foreign Key -> `dim_fund` | Identifying AMFI code |
| `date` | DATE | Primary Key (Composite) | Trading date |
| `nav` | FLOAT | | Net Asset Value (per-unit price) |
| `is_forward_filled`| BOOLEAN | | Flag indicating if value was forward-filled |

#### 3. `fact_transactions` (Investor Transactions Fact Table)
| Column Name | Data Type | Key / Constraint | Description |
|-------------|-----------|------------------|-------------|
| `transaction_id`| VARCHAR(50) | Primary Key | Unique transaction identifier |
| `investor_id` | VARCHAR(50) | | Anonymised investor ID |
| `amfi_code` | VARCHAR(10) | Foreign Key -> `dim_fund` | Target scheme AMFI code |
| `transaction_date`| DATE | | Date the transaction took place |
| `transaction_type`| VARCHAR(20) | | SIP, Lumpsum, or Redemption |
| `amount_inr` | FLOAT | | Transaction amount in INR |
| `units` | FLOAT | | Number of units purchased or redeemed |

---

## 4. ETL Process & Data Cleaning

Daily NAV histories obtained from AMFI frequently contain gaps due to weekends, public holidays, or non-valuation days. To support correct rolling quantitative calculations (such as volatility or rolling Sharpe ratios), the ETL pipeline implements the following operations:

1. **Type Cast Standardisation:** All AMFI codes are cast to string representations. Transaction types and categories are standardised.
2. **Missing NAV Imputation (Forward-Fill):** Daily records are generated for all calendar days from January 1, 2022, to December 31, 2025. Missing values are filled with the previous day's NAV (`ffill`), and the boolean `is_forward_filled` flag is set to `True` for audited visibility.
3. **Database Integrity:** SQL tables are dropped and rebuilt using transactional commits. Index constraints are added to `fact_nav(amfi_code, date)` and `fact_transactions(investor_id)` to ensure sub-second query performance.

---

## 5. Quantitative Analytics Methodology

### A. Performance & Returns Analysis
* **Daily Return ($R_t$):**
  $$R_t = \frac{NAV_t - NAV_{t-1}}{NAV_{t-1}}$$
* **Compound Annual Growth Rate (CAGR):**
  $$CAGR = \left( \frac{NAV_{end}}{NAV_{start}} \right)^{\frac{1}{n}} - 1$$
  *(Where $n$ represents the period in years).*

### B. Risk-Adjusted Return Metrics
* **Sharpe Ratio:** Measures excess return per unit of total risk (standard deviation of daily returns, annualised):
  $$\text{Sharpe} = \frac{R_p - R_f}{\sigma_p} \times \sqrt{252}$$
  *(RBI risk-free rate proxy $R_f = 6.5\%$)*
* **Sortino Ratio:** Measures return relative to downside risk (standard deviation of negative daily returns, annualised):
  $$\text{Sortino} = \frac{R_p - R_f}{\sigma_{downside}} \times \sqrt{252}$$
* **Maximum Drawdown (MDD):** Captures the largest peak-to-trough drop in NAV:
  $$\text{Drawdown}_t = \frac{NAV_t - \max(NAV_{1..t})}{\max(NAV_{1..t})}$$
  $$\text{MDD} = \min(\text{Drawdown}_t)$$

### C. Advanced Risk Metrics
* **Value at Risk (VaR 95%):** The 5th percentile of daily return distributions, representing the maximum daily loss with 95% confidence.
* **Conditional Value at Risk (CVaR 95%):** The average loss in the worst 5% of cases (mean of returns less than or equal to VaR).
* **Sector Concentration (Herfindahl-Hirschman Index - HHI):** Sum of the squared weights of sectors in a scheme's portfolio. Lower values imply high diversification:
  $$\text{HHI} = \sum_{i=1}^{k} w_i^2$$

---

## 6. Fund Recommender Engine

The recommendation CLI (`scripts/recommender.py`) dynamically rates funds and filters choices based on investor risk profiles:

### Risk Profiles:
1. **Conservative:** Filters for `Debt` or low-volatility funds. Prioritizes low Max Drawdown and low Beta.
2. **Moderate:** Balanced equity & hybrid options. Balanced Sharpe and CAGR priorities.
3. **Aggressive:** Equity schemes (Small Cap, Mid Cap, Sectoral). Prioritizes high Alpha and high 3-Year CAGR.

### Scoring Weights (0–100 Scale):
* **3-Year CAGR:** 30%
* **Sharpe Ratio:** 25%
* **Alpha:** 20%
* **Expense Ratio (inverse):** 15%
* **Max Drawdown (inverse):** 10%

---

## 7. Streamlit Dashboard User Guide

The Streamlit dashboard (`dashboard/app.py`) provides an interactive interface to visualise the calculated metrics:

### Tabs Layout:
1. **📈 Fund Performance:**
   * Contains interactive multi-level **slicers** (Category, AMC, Risk Rating) to dynamically filter the schemes list.
   * Shows indexed NAV line charts (indexed to base 100) overlayed with Nifty 50 and Nifty 100 indices.
   * Display cards for 3-Year CAGR and Sharpe ratios.
2. **👤 Investor Insights:**
   * Pie chart representing Transaction types (SIP vs Lumpsum vs Redemption).
   * Bar charts representing monthly SIP volumes and top funds by investment volume.
   * **Investor Cohort Analysis:** Shows the growth of unique investors and average SIP amounts across different registration cohorts.
3. **⚖️ Risk & Ratios:**
   * Risk summary table (Sharpe, Sortino, Max Drawdown).
   * VaR vs CVaR scatter plot.
   * Alpha vs Beta scatter plot (with bubble size representing $R^2$).
4. **🏆 Fund Scorecard:**
   * Top 10 leaderboards based on composite scores.
   * Full heat-mapped scorecard table for all 40 funds using dynamic colour stylers.
   * Risk-Return Quadrant visualization.

---

## 8. Automated Reporting Infrastructure

Dynamic report generators compile raw output into publication-ready documents:
* **`generate_pdf.py`**: Utilizes the ReportLab layout engine to produce a professional multi-page document. Includes styling sheets, formatted summary tables, and page-budget controls to build charts directly into the layout.
* **`generate_pptx.py`**: Generates a 15-slide presentation deck containing executive overviews, methodology diagrams, category breakdowns, risk scatter charts, and leaderboard tables.

---

## 9. Final Verification & Pipeline Results

The master pipeline was executed to verify all deliverables. Output logs:

```
[21:28:56] [INFO] Start: 2026-06-18 21:28:56
[21:28:56] [INFO] Working dir: C:\Users\acer\OneDrive\Pictures\Desktop\Capstone Project I - Mutual Fund Analytics
============================================================
   Phase 1: ETL Pipeline — Data Cleaning & SQLite Load
============================================================
[21:28:56] [INFO] ▶  Clean all CSVs and load SQLite star schema
[21:29:08] [OK  ]    ✅ Done in 12.4s
============================================================
   Phase 6: Report Generation (PPTX + PDF)
============================================================
[21:29:13] [INFO] ▶  Generate PowerPoint Presentation (15 slides)
[21:29:16] [OK  ]    ✅ Done in 2.7s
[21:29:16] [INFO] ▶  Generate PDF Final Report (10 sections)
[21:29:21] [OK  ]    ✅ Done in 5.8s
============================================================
   Final Deliverable Verification
============================================================
   ✅  21,835,776 bytes  SQLite Database
   ✅      10,898 bytes  Fund Scorecard CSV
   ✅       1,980 bytes  Alpha Beta CSV
   ✅       3,644 bytes  VaR/CVaR Report
   ✅         256 bytes  Cohort Analysis
   ✅      42,574 bytes  SIP Continuity
   ✅       2,262 bytes  Sector HHI
   ✅     934,300 bytes  Benchmark Chart
   ✅     929,990 bytes  Rolling Sharpe Chart
   ✅     338,217 bytes  Sector HHI Chart
   ✅   3,709,082 bytes  Final Report PDF
   ✅   2,686,156 bytes  Presentation PPTX
   ✅      33,103 bytes  Streamlit Dashboard

🎉  PIPELINE COMPLETE — All deliverables ready!
```

---

## 10. Conclusion & Recommendations
* **Diversification Advantage:** Funds displaying low Sector HHI indexes consistently demonstrated lower downside risk metrics (lower CVaR 95%) and superior Sortino ratios during the 2024 market corrections.
* **Cost Efficiency Impact:** A strong negative correlation exists between expense ratio percentages and composite scorecard ratings. Schemes that maintain low cost drag (under 1.0%) outperformed comparable peers in the 3-Year CAGR rankings.
* **Risk-Based Asset Allocation:** Based on the recommendation engine, conservative profiles should allocate to Debt schemes showing low Beta, while aggressive profiles are recommended to target high-Alpha large/mid-cap funds.
