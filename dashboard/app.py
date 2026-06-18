"""
Bluestock Mutual Fund Analytics - Interactive Streamlit Dashboard
Day 5 Deliverable: 4-Tab Interactive Web Dashboard
"""
import streamlit as st
import pandas as pd
import numpy as np
import sqlite3
import os
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings("ignore")

# ─── Page Configuration ────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bluestock MF Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    .main-header h1 { color: #e2e8f0; font-size: 2.2rem; font-weight: 700; margin: 0; }
    .main-header p  { color: #94a3b8; font-size: 1rem; margin: 0.3rem 0 0; }

    .metric-card {
        background: linear-gradient(135deg, #1e293b, #0f172a);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        box-shadow: 0 4px 16px rgba(0,0,0,0.2);
    }
    .metric-card .label { color: #94a3b8; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; }
    .metric-card .value { color: #f1f5f9; font-size: 1.8rem; font-weight: 700; margin-top: 0.3rem; }
    .metric-card .delta { font-size: 0.9rem; margin-top: 0.2rem; }
    .delta-positive { color: #22c55e; }
    .delta-negative { color: #ef4444; }

    div[data-testid="stTabs"] [data-baseweb="tab"] {
        font-weight: 600;
        font-size: 0.95rem;
        padding: 0.6rem 1.5rem;
        border-radius: 8px 8px 0 0;
    }
    div[data-testid="stTabs"] [aria-selected="true"] {
        background: linear-gradient(135deg, #3b82f6, #2563eb);
        color: white;
    }

    .sidebar-title { color: #e2e8f0; font-weight: 700; font-size: 1.1rem; margin-bottom: 0.5rem; }
    .stSelectbox label, .stMultiselect label, .stSlider label { color: #cbd5e1 !important; font-weight: 500; }

    /* Fix Plotly crosshair cursor showing as '+' */
    .js-plotly-plot .plotly .nsewdrag,
    .js-plotly-plot .plotly .drag,
    .js-plotly-plot .plotly .cursor-crosshair {
        cursor: default !important;
    }
    .js-plotly-plot .plotly .hoverlayer .pointer {
        cursor: pointer !important;
    }
</style>
""", unsafe_allow_html=True)

# ─── Paths ───────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH    = os.path.join(BASE_DIR, "data", "db", "bluestock_mf.db")
PROC_DIR   = os.path.join(BASE_DIR, "data", "processed")
CHARTS_DIR = os.path.join(BASE_DIR, "charts")

# ─── Data Loaders ────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def load_db_table(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql_query(query, conn)
    conn.close()
    return df

@st.cache_data(ttl=3600)
def load_csv(filename: str) -> pd.DataFrame:
    path = os.path.join(BASE_DIR, filename)
    if os.path.exists(path):
        return pd.read_csv(path)
    alt = os.path.join(PROC_DIR, filename)
    if os.path.exists(alt):
        return pd.read_csv(alt)
    return pd.DataFrame()

@st.cache_data(ttl=3600)
def load_nav_history() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(PROC_DIR, "02_nav_history.csv"))
    df["date"] = pd.to_datetime(df["date"])
    df["amfi_code"] = df["amfi_code"].astype(str)
    return df

@st.cache_data(ttl=3600)
def load_transactions() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(PROC_DIR, "08_investor_transactions.csv"))
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    df["amfi_code"] = df["amfi_code"].astype(str)
    return df

@st.cache_data(ttl=3600)
def load_fund_master() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(PROC_DIR, "01_fund_master.csv"))
    df["amfi_code"] = df["amfi_code"].astype(str)
    return df

@st.cache_data(ttl=3600)
def load_scorecard() -> pd.DataFrame:
    path = os.path.join(BASE_DIR, "fund_scorecard.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()

@st.cache_data(ttl=3600)
def load_benchmarks() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(PROC_DIR, "10_benchmark_indices.csv"))
    df["date"] = pd.to_datetime(df["date"])
    df["close_value"] = pd.to_numeric(df["close_value"], errors="coerce")
    df = df.pivot(index="date", columns="index_name", values="close_value").reset_index()
    return df

@st.cache_data(ttl=3600)
def load_alpha_beta() -> pd.DataFrame:
    path = os.path.join(BASE_DIR, "alpha_beta.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()

# ─── Header ──────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>📊 Bluestock Mutual Fund Analytics</h1>
    <p>Capstone Project I — End-to-End Mutual Fund Intelligence Platform</p>
</div>
""", unsafe_allow_html=True)

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="sidebar-title">🎛️ Dashboard Controls</div>', unsafe_allow_html=True)
    st.markdown("---")

    fund_master = load_fund_master()

    # Category Slicer
    categories = sorted(fund_master["category"].dropna().unique().tolist())
    selected_cats = st.multiselect("Filter by Category", options=categories, default=categories)

    # Fund House Slicer
    fund_houses = sorted(fund_master["fund_house"].dropna().unique().tolist())
    selected_houses = st.multiselect("Filter by Fund House", options=fund_houses, default=fund_houses)

    # Risk Rating Slicer
    risk_cats = sorted(fund_master["risk_category"].dropna().unique().tolist())
    selected_risks = st.multiselect("Filter by Risk Rating", options=risk_cats, default=risk_cats)

    # Filter Master based on Slicers
    filtered_master = fund_master[
        (fund_master["category"].isin(selected_cats)) &
        (fund_master["fund_house"].isin(selected_houses)) &
        (fund_master["risk_category"].isin(selected_risks))
    ]

    all_funds = filtered_master[["amfi_code", "scheme_name"]].drop_duplicates()
    fund_options = dict(zip(all_funds["scheme_name"], all_funds["amfi_code"]))
    options_list = list(fund_options.keys())

    selected_fund_names = st.multiselect(
        "Select Funds to Analyse",
        options=options_list,
        default=options_list[:5] if len(options_list) >= 5 else options_list,
        key="global_funds"
    )
    selected_amfi_codes = [fund_options[f] for f in selected_fund_names if f in fund_options]

    st.markdown("---")
    date_range = st.date_input(
        "Date Range",
        value=[pd.Timestamp("2022-01-01"), pd.Timestamp("2025-12-31")],
        key="global_dates"
    )
    st.markdown("---")
    st.info("📁 Data source: Bluestock MF SQLite DB  \n🔄 Refresh: Cached 1 hour")

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📈  Fund Performance",
    "👤  Investor Insights",
    "⚖️  Risk & Ratios",
    "🏆  Fund Scorecard"
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — FUND PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("📈 Fund NAV Performance & CAGR Analysis")

    nav_df   = load_nav_history()
    bench_df = load_benchmarks()

    if not selected_amfi_codes:
        st.warning("Please select at least one fund from the sidebar.")
    else:
        # NAV Trend Chart
        start_dt = pd.Timestamp(date_range[0]) if len(date_range) == 2 else pd.Timestamp("2022-01-01")
        end_dt   = pd.Timestamp(date_range[1]) if len(date_range) == 2 else pd.Timestamp("2025-12-31")

        filtered_nav = nav_df[
            (nav_df["amfi_code"].isin(selected_amfi_codes)) &
            (nav_df["date"] >= start_dt) &
            (nav_df["date"] <= end_dt)
        ].copy()

        # Normalise to 100 for comparison
        if not filtered_nav.empty:
            filtered_nav = filtered_nav.sort_values(["amfi_code", "date"])
            filtered_nav["nav_indexed"] = filtered_nav.groupby("amfi_code")["nav"].transform(lambda x: x / x.iloc[0] * 100)
            fig_nav = px.line(
                filtered_nav, x="date", y="nav_indexed",
                color="scheme_name",
                title="NAV Trend (Indexed to 100)",
                labels={"nav_indexed": "Indexed NAV", "date": "Date", "scheme_name": "Fund"},
                template="plotly_dark"
            )
            fig_nav.update_layout(
                plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0",
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
                height=450
            )
            st.plotly_chart(fig_nav, use_container_width=True)

        # KPI Metrics Row
        st.markdown("### 📊 Key Performance Indicators")
        scorecard = load_scorecard()

        if not scorecard.empty and "amfi_code" in scorecard.columns:
            scorecard["amfi_code"] = scorecard["amfi_code"].astype(str)
            sel_sc = scorecard[scorecard["amfi_code"].isin(selected_amfi_codes)]
        else:
            sel_sc = pd.DataFrame()

        # Column mapping
        SCORE_COL = "scorecard_score"
        CAGR3_COL = "cagr_3yr_pct"
        DD_COL    = "max_drawdown_pct"
        ER_COL    = "expense_ratio_pct"

        if not sel_sc.empty:
            cols = st.columns(min(len(sel_sc), 5))
            for i, (_, row) in enumerate(sel_sc.head(5).iterrows()):
                with cols[i]:
                    cagr_val   = f"{row[CAGR3_COL]:.2f}%" if CAGR3_COL in row.index and pd.notna(row[CAGR3_COL]) else "N/A"
                    sharpe_val = f"{row['sharpe_ratio']:.2f}" if 'sharpe_ratio' in row.index and pd.notna(row['sharpe_ratio']) else "N/A"
                    delta_class = "delta-positive" if CAGR3_COL in row.index and pd.notna(row[CAGR3_COL]) and row[CAGR3_COL] > 0 else "delta-negative"
                    name = str(row.get("scheme_name", "Fund"))[:25] + "..."
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="label">{name}</div>
                        <div class="value">{cagr_val}</div>
                        <div class="delta {delta_class}">3Y CAGR | Sharpe: {sharpe_val}</div>
                    </div>""", unsafe_allow_html=True)

        # CAGR Comparison Table
        st.markdown("### 📋 CAGR Comparison Table")
        if not sel_sc.empty:
            cagr_cols = [c for c in ["scheme_name", "cagr_1yr_pct", CAGR3_COL, "cagr_5yr_proxy_pct", ER_COL, SCORE_COL] if c in sel_sc.columns]
            display_df = sel_sc[cagr_cols].copy().rename(columns={
                "cagr_1yr_pct": "1Y CAGR%", CAGR3_COL: "3Y CAGR%",
                "cagr_5yr_proxy_pct": "5Y CAGR%", ER_COL: "Expense Ratio%", SCORE_COL: "Score"
            })
            st.dataframe(display_df, use_container_width=True, hide_index=True)

        # Benchmark Overlay
        st.markdown("### 📌 Benchmark Comparison (Nifty 50 & Nifty 100)")
        bench_cols = bench_df.columns.tolist()
        nifty_cols = [c for c in bench_cols if "nifty" in c.lower() or "index" in c.lower()]
        if nifty_cols and not filtered_nav.empty:
            bench_filtered = bench_df[(bench_df["date"] >= start_dt) & (bench_df["date"] <= end_dt)].copy()
            bench_filtered = bench_filtered.sort_values("date")
            fig_bench = go.Figure()
            if len(filtered_nav) > 0 and "amfi_code" in filtered_nav.columns and len(selected_amfi_codes) > 0:
                top_fund = filtered_nav[filtered_nav["amfi_code"].astype(str) == str(selected_amfi_codes[0])].sort_values("date")
                if len(top_fund) > 0:
                    fig_bench.add_trace(go.Scatter(
                        x=top_fund["date"], y=top_fund["nav_indexed"],
                        mode="lines", name=top_fund["scheme_name"].iloc[0] if "scheme_name" in top_fund.columns else "Fund",
                        line=dict(width=2.5, color="#3b82f6")
                    ))
            for nc in nifty_cols[:2]:
                if nc in bench_filtered.columns:
                    numeric_col = pd.to_numeric(bench_filtered[nc], errors='coerce')
                    if not numeric_col.dropna().empty:
                        idx_series = numeric_col / numeric_col.dropna().iloc[0] * 100
                        fig_bench.add_trace(go.Scatter(
                            x=bench_filtered["date"], y=idx_series,
                            mode="lines", name=nc,
                            line=dict(width=2, dash="dash")
                        ))
            fig_bench.update_layout(
                template="plotly_dark", plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0", height=380,
                title="Fund vs Benchmark (Indexed to 100)",
                xaxis_title="Date", yaxis_title="Indexed Value"
            )
            st.plotly_chart(fig_bench, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — INVESTOR INSIGHTS
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("👤 Investor Demographics & Transaction Analysis")

    txn_df = load_transactions()

    # Summary KPIs
    total_investors = txn_df["investor_id"].nunique() if not txn_df.empty else 0
    total_txn       = len(txn_df)
    sip_txn         = txn_df[txn_df["transaction_type"] == "SIP"] if not txn_df.empty else pd.DataFrame()
    total_sip_val   = sip_txn["amount_inr"].sum() if not sip_txn.empty else 0
    avg_sip         = sip_txn["amount_inr"].mean() if not sip_txn.empty else 0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("👤 Total Investors", f"{total_investors:,}")
    with k2:
        st.metric("📋 Total Transactions", f"{total_txn:,}")
    with k3:
        st.metric("💰 Total SIP Value", f"₹{total_sip_val/1e7:.1f} Cr")
    with k4:
        st.metric("📊 Avg SIP Amount", f"₹{avg_sip:,.0f}")

    st.markdown("---")

    col_l, col_r = st.columns(2)

    # Transaction Type Breakdown
    with col_l:
        st.markdown("#### Transaction Type Breakdown")
        if not txn_df.empty and "transaction_type" in txn_df.columns:
            type_counts = txn_df["transaction_type"].value_counts().reset_index()
            type_counts.columns = ["Type", "Count"]
            fig_type = px.pie(
                type_counts, names="Type", values="Count",
                color_discrete_sequence=px.colors.sequential.Plasma_r,
                template="plotly_dark", hole=0.45
            )
            fig_type.update_layout(
                plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0", height=330,
                legend=dict(orientation="h", yanchor="bottom", y=-0.2)
            )
            st.plotly_chart(fig_type, use_container_width=True)

    # Monthly SIP Volume
    with col_r:
        st.markdown("#### Monthly SIP Volume Trend")
        if not sip_txn.empty:
            sip_monthly = sip_txn.copy()
            sip_monthly["month"] = sip_monthly["transaction_date"].dt.to_period("M").dt.to_timestamp()
            sip_vol = sip_monthly.groupby("month")["amount_inr"].sum().reset_index()
            fig_sip = px.bar(
                sip_vol, x="month", y="amount_inr",
                labels={"amount_inr": "SIP Volume (₹)", "month": "Month"},
                color="amount_inr", color_continuous_scale="blues",
                template="plotly_dark"
            )
            fig_sip.update_layout(
                plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0", height=330,
                coloraxis_showscale=False
            )
            st.plotly_chart(fig_sip, use_container_width=True)

    # SIP per Fund
    st.markdown("#### Top Funds by SIP Investment Volume")
    if not sip_txn.empty:
        sip_fund = sip_txn.merge(fund_master[["amfi_code","scheme_name"]], on="amfi_code", how="left")
        sip_by_fund = sip_fund.groupby("scheme_name")["amount_inr"].sum().reset_index().sort_values("amount_inr", ascending=False).head(15)
        fig_sfund = px.bar(
            sip_by_fund, x="amount_inr", y="scheme_name",
            orientation="h",
            labels={"amount_inr": "Total SIP (₹)", "scheme_name": "Fund"},
            color="amount_inr", color_continuous_scale="viridis",
            template="plotly_dark"
        )
        fig_sfund.update_layout(
            plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
            font_color="#e2e8f0", height=450,
            coloraxis_showscale=False,
            yaxis=dict(categoryorder="total ascending")
        )
        st.plotly_chart(fig_sfund, use_container_width=True)

    # Cohort Analysis
    st.markdown("#### 🔵 Investor Cohort Analysis")
    cohort_path = os.path.join(BASE_DIR, "cohort_analysis.csv")
    if os.path.exists(cohort_path):
        cohort_df = pd.read_csv(cohort_path)
        if "cohort_year" in cohort_df.columns:
            cohort_df["cohort_year"] = cohort_df["cohort_year"].astype(str)
        fig_cohort = px.bar(
            cohort_df, x="cohort_year", y="unique_investors",
            text="unique_investors",
            color="avg_sip_amount", color_continuous_scale="sunset",
            labels={"cohort_year": "Cohort Year", "unique_investors": "Investors"},
            title="Investors by Cohort Year (Colour = Avg SIP Amount)",
            template="plotly_dark"
        )
        fig_cohort.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a", font_color="#e2e8f0", height=380)
        st.plotly_chart(fig_cohort, use_container_width=True)
    else:
        st.info("Cohort analysis data will appear after running `run_pipeline.py`.")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — RISK & RATIOS
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("⚖️ Risk Metrics: Sharpe, Sortino, VaR, Alpha/Beta")

    scorecard = load_scorecard()
    ab_df     = load_alpha_beta()

    # Risk Summary Table
    if not scorecard.empty:
        st.markdown("#### 📋 Complete Risk Metrics Summary")
        risk_cols = [c for c in ["scheme_name","sharpe_ratio","sortino_ratio","max_drawdown","cagr_3yr","expense_ratio","composite_score"] if c in scorecard.columns]
        risk_df = scorecard[risk_cols].copy()
        if "cagr_3yr" in risk_df.columns:
            risk_df["cagr_3yr"] = (risk_df["cagr_3yr"]*100).round(2).astype(str) + "%"
        if "max_drawdown" in risk_df.columns:
            risk_df["max_drawdown"] = (risk_df["max_drawdown"]*100).round(2).astype(str) + "%"
        if "sharpe_ratio" in risk_df.columns:
            risk_df["sharpe_ratio"] = risk_df["sharpe_ratio"].round(3)
        if "sortino_ratio" in risk_df.columns:
            risk_df["sortino_ratio"] = risk_df["sortino_ratio"].round(3)
        st.dataframe(risk_df, use_container_width=True, hide_index=True)

    col_a, col_b = st.columns(2)

    # Sharpe Ratio Bar Chart
    with col_a:
        st.markdown("#### Sharpe Ratio Ranking")
        if not scorecard.empty and "sharpe_ratio" in scorecard.columns:
            top_sharpe = scorecard.nlargest(15, "sharpe_ratio")[["scheme_name","sharpe_ratio"]]
            fig_sharpe = px.bar(
                top_sharpe, x="sharpe_ratio", y="scheme_name",
                orientation="h", color="sharpe_ratio",
                color_continuous_scale="greens",
                labels={"sharpe_ratio": "Sharpe Ratio", "scheme_name": "Fund"},
                template="plotly_dark"
            )
            fig_sharpe.update_layout(
                plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0", height=420,
                coloraxis_showscale=False,
                yaxis=dict(categoryorder="total ascending")
            )
            st.plotly_chart(fig_sharpe, use_container_width=True)

    # Max Drawdown
    with col_b:
        st.markdown("#### Maximum Drawdown")
        if not scorecard.empty and DD_COL in scorecard.columns:
            dd_df = scorecard[["scheme_name", DD_COL]].copy()
            worst_dd = dd_df.nsmallest(15, DD_COL)
            fig_dd = px.bar(
                worst_dd, x=DD_COL, y="scheme_name",
                orientation="h", color=DD_COL,
                color_continuous_scale="reds",
                labels={DD_COL: "Max Drawdown (%)", "scheme_name": "Fund"},
                template="plotly_dark"
            )
            fig_dd.update_layout(
                plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0", height=420,
                coloraxis_showscale=False,
                yaxis=dict(categoryorder="total descending")
            )
            st.plotly_chart(fig_dd, use_container_width=True)

    # VaR/CVaR
    st.markdown("#### 🎯 VaR & CVaR Analysis (95% Confidence)")
    var_path = os.path.join(BASE_DIR, "var_cvar_report.csv")
    if os.path.exists(var_path):
        var_df = pd.read_csv(var_path)
        fig_var = px.scatter(
            var_df, x="var_95_pct", y="cvar_95_pct",
            hover_name="scheme_name",
            color="cvar_95_pct", color_continuous_scale="reds",
            size=abs(var_df["cvar_95_pct"]),
            labels={"var_95_pct": "VaR 95% (%)", "cvar_95_pct": "CVaR 95% (%)"},
            title="VaR vs CVaR Scatter (Lower = Less Risk)",
            template="plotly_dark"
        )
        fig_var.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a", font_color="#e2e8f0", height=420)
        st.plotly_chart(fig_var, use_container_width=True)

        st.markdown("**Top 10 Riskiest Funds (by CVaR)**")
        st.dataframe(
            var_df.nsmallest(10, "cvar_95_pct")[["scheme_name","var_95_pct","cvar_95_pct"]].round(3),
            use_container_width=True, hide_index=True
        )
    else:
        st.info("VaR/CVaR data will appear after running `run_pipeline.py`.")

    # Alpha/Beta
    st.markdown("#### 📡 Alpha & Beta (OLS Regression vs Benchmark)")
    if not ab_df.empty:
        # Standardise columns and merge scheme_name
        if "amfi_code" in ab_df.columns:
            ab_df["amfi_code"] = ab_df["amfi_code"].astype(str)
            fund_master = load_fund_master()
            if not fund_master.empty:
                ab_df = ab_df.merge(fund_master[["amfi_code", "scheme_name"]].drop_duplicates(), on="amfi_code", how="left")
        
        if "alpha" in ab_df.columns and "alpha_annualised" not in ab_df.columns:
            ab_df = ab_df.rename(columns={"alpha": "alpha_annualised"})
            
        if "alpha_annualised" in ab_df.columns and "beta" in ab_df.columns:
            ab_display = ab_df.copy()
            if "alpha_annualised" in ab_display.columns:
                ab_display["alpha_annualised"] = ab_display["alpha_annualised"].round(4)
            if "beta" in ab_display.columns:
                ab_display["beta"] = ab_display["beta"].round(4)
            
            fig_ab = px.scatter(
                ab_display, x="beta", y="alpha_annualised",
                hover_name="scheme_name" if "scheme_name" in ab_display.columns else None,
                color="alpha_annualised", color_continuous_scale="RdYlGn",
                size=ab_display.get("r_squared", pd.Series([10]*len(ab_display))).fillna(1) * 30 + 5,
                labels={"alpha_annualised": "Alpha (Annualised)", "beta": "Beta"},
                title="Alpha vs Beta (Bubble size = R²)",
                template="plotly_dark"
            )
            fig_ab.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="α=0")
            fig_ab.add_vline(x=1, line_dash="dash", line_color="gray", annotation_text="β=1")
            fig_ab.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a", font_color="#e2e8f0", height=420)
            st.plotly_chart(fig_ab, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — FUND SCORECARD
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("🏆 Composite Fund Scorecard & Recommendations")

    scorecard = load_scorecard()

    # Column mapping
    SCORE_COL = "scorecard_score"
    CAGR3_COL = "cagr_3yr_pct"
    DD_COL    = "max_drawdown_pct"

    if scorecard.empty:
        st.warning("Scorecard data not found. Run the pipeline first.")
    else:
        # Top 10 Leaderboard
        st.markdown("### 🥇 Top 10 Fund Leaderboard")
        score_col = SCORE_COL if SCORE_COL in scorecard.columns else scorecard.columns[-1]
        top10 = scorecard.nlargest(10, score_col).reset_index(drop=True)
        top10.index = top10.index + 1

        fig_top10 = px.bar(
            top10, x=score_col, y="scheme_name",
            orientation="h",
            color=score_col, color_continuous_scale="plasma",
            text=score_col,
            labels={score_col: "Composite Score (0–100)", "scheme_name": "Fund"},
            title="Top 10 Funds by Composite Score",
            template="plotly_dark"
        )
        fig_top10.update_traces(texttemplate="%{text:.1f}", textposition="outside")
        fig_top10.update_layout(
            plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
            font_color="#e2e8f0", height=450,
            coloraxis_showscale=False,
            yaxis=dict(categoryorder="total ascending")
        )
        st.plotly_chart(fig_top10, use_container_width=True)

        # Full Scorecard Table
        st.markdown("### 📊 Full Scorecard — All 40 Funds")
        display_cols = [c for c in ["scheme_name", SCORE_COL, CAGR3_COL, "sharpe_ratio", "sortino_ratio", DD_COL, "expense_ratio_pct"] if c in scorecard.columns]
        full_sc = scorecard[display_cols].sort_values(score_col, ascending=False).reset_index(drop=True)
        full_sc.index = full_sc.index + 1

        def colour_score(val):
            if isinstance(val, (int, float)):
                if val >= 70: return "background-color: #166534; color: #bbf7d0"
                elif val >= 50: return "background-color: #713f12; color: #fef9c3"
                else: return "background-color: #7f1d1d; color: #fecaca"
            return ""

        if hasattr(full_sc.style, "map"):
            styled = full_sc.style.map(colour_score, subset=[score_col] if score_col in full_sc.columns else [])
        else:
            styled = full_sc.style.applymap(colour_score, subset=[score_col] if score_col in full_sc.columns else [])
        st.dataframe(styled, use_container_width=True)

        # Risk-Return Quadrant
        st.markdown("### 🔷 Risk-Return Quadrant")
        if "sharpe_ratio" in scorecard.columns and CAGR3_COL in scorecard.columns:
            fig_quad = px.scatter(
                scorecard,
                x="sharpe_ratio", y=CAGR3_COL,
                hover_name="scheme_name",
                color=score_col,
                color_continuous_scale="plasma",
                size=score_col,
                labels={"sharpe_ratio": "Sharpe Ratio", CAGR3_COL: "3-Year CAGR (%)"},
                title="Risk-Return Quadrant (Bubble size = Composite Score)",
                template="plotly_dark"
            )
            med_sharpe = scorecard["sharpe_ratio"].median()
            med_cagr   = scorecard[CAGR3_COL].median()
            fig_quad.add_hline(y=med_cagr, line_dash="dot", line_color="#64748b")
            fig_quad.add_vline(x=med_sharpe, line_dash="dot", line_color="#64748b")
            fig_quad.update_layout(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a", font_color="#e2e8f0", height=500)
            st.plotly_chart(fig_quad, use_container_width=True)

        # Sector Concentration HHI
        hhi_path = os.path.join(BASE_DIR, "sector_hhi.csv")
        if os.path.exists(hhi_path):
            st.markdown("### 🏭 Sector Concentration Risk (HHI)")
            hhi_df = pd.read_csv(hhi_path)
            fig_hhi = px.bar(
                hhi_df.head(20), x="sector_hhi", y="scheme_name",
                orientation="h", color="sector_hhi",
                color_continuous_scale="oranges",
                labels={"sector_hhi": "HHI Score", "scheme_name": "Fund"},
                title="Sector Concentration — Top 20 Most Concentrated Funds",
                template="plotly_dark"
            )
            fig_hhi.update_layout(
                plot_bgcolor="#0f172a", paper_bgcolor="#0f172a",
                font_color="#e2e8f0", height=450,
                coloraxis_showscale=False,
                yaxis=dict(categoryorder="total ascending")
            )
            st.plotly_chart(fig_hhi, use_container_width=True)

        # Recommender Panel
        st.markdown("### 🤖 Risk-Based Fund Recommender")
        risk_profile = st.selectbox(
            "Select your Risk Profile",
            ["Conservative", "Moderate", "Aggressive"],
            key="risk_profile"
        )
        if st.button("🔍 Get Recommendations", key="recommend_btn"):
            if risk_profile == "Conservative":
                crit = (scorecard[DD_COL] >= -15) if DD_COL in scorecard.columns else pd.Series([True]*len(scorecard))
            elif risk_profile == "Moderate":
                crit = (scorecard[DD_COL] >= -25) if DD_COL in scorecard.columns else pd.Series([True]*len(scorecard))
            else:
                crit = pd.Series([True]*len(scorecard))

            display_cols = [c for c in ["scheme_name", SCORE_COL, CAGR3_COL, "sharpe_ratio", DD_COL, "expense_ratio_pct"] if c in scorecard.columns]
            recs = scorecard[crit].nlargest(5, score_col)[display_cols]
            st.success(f"✅ Top 5 Recommended Funds for **{risk_profile}** Investors")
            st.dataframe(recs.reset_index(drop=True), use_container_width=True, hide_index=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#475569; font-size:0.85rem; padding:1rem 0;">
    📊 Bluestock Mutual Fund Analytics Capstone | Built with Python + Streamlit + Plotly<br>
    Data: AMFI India | Benchmark: NSE Nifty | Risk-free Rate: 6.5% (RBI Repo Rate Proxy)
</div>
""", unsafe_allow_html=True)
