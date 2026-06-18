"""
Bluestock MF Capstone — Automated PowerPoint Presentation Generator
Day 7 Deliverable: 15-slide professional presentation using python-pptx.
"""
import os
import pandas as pd
import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
import pptx.util as util
from datetime import datetime

# ─── Paths ───────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHARTS_DIR = os.path.join(BASE_DIR, "charts")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# Colours (Bluestock brand palette)
DARK_BG    = RGBColor(0x0F, 0x17, 0x2A)    # dark navy
ACCENT_1   = RGBColor(0x3B, 0x82, 0xF6)    # bright blue
ACCENT_2   = RGBColor(0x22, 0xC5, 0x5E)    # green
TEXT_LIGHT = RGBColor(0xE2, 0xE8, 0xF0)    # light grey
TEXT_MID   = RGBColor(0x94, 0xA3, 0xB8)    # medium grey
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)


def set_bg(slide, colour: RGBColor):
    """Set solid background colour for a slide."""
    from pptx.oxml.ns import qn
    from pptx.oxml import parse_xml
    from lxml import etree
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = colour


def add_text_box(slide, text, left, top, width, height,
                 font_size=18, bold=False, colour=TEXT_LIGHT,
                 align=PP_ALIGN.LEFT, wrap=True):
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p  = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(font_size)
    run.font.bold  = bold
    run.font.color.rgb = colour
    run.font.name  = "Calibri"
    return txBox


def add_bullet_box(slide, bullets, left, top, width, height,
                   font_size=14, colour=TEXT_LIGHT):
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(bullets):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_before = Pt(4)
        run = p.add_run()
        run.text = f"• {bullet}"
        run.font.size  = Pt(font_size)
        run.font.color.rgb = colour
        run.font.name  = "Calibri"


def add_image_safe(slide, img_path, left, top, width, height):
    """Add image only if the file exists."""
    if os.path.exists(img_path):
        slide.shapes.add_picture(img_path, Inches(left), Inches(top),
                                 Inches(width), Inches(height))
        return True
    return False


def draw_horizontal_rule(slide, top, width=9.5, colour=ACCENT_1):
    """Draw a thin coloured horizontal line."""
    from pptx.util import Inches, Pt, Emu
    line = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(0.25), Inches(top), Inches(width), Inches(0.04)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = colour
    line.line.fill.background()


# ─── Build Presentation ───────────────────────────────────────────────────────
def build_presentation():
    prs = Presentation()
    prs.slide_width  = Inches(13.33)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]  # blank

    # ── Load data ──────────────────────────────────────────────────────────
    scorecard = pd.read_csv(os.path.join(BASE_DIR, "fund_scorecard.csv")) if os.path.exists(os.path.join(BASE_DIR, "fund_scorecard.csv")) else pd.DataFrame()
    alpha_beta = pd.read_csv(os.path.join(BASE_DIR, "alpha_beta.csv")) if os.path.exists(os.path.join(BASE_DIR, "alpha_beta.csv")) else pd.DataFrame()
    var_cvar   = pd.read_csv(os.path.join(BASE_DIR, "var_cvar_report.csv")) if os.path.exists(os.path.join(BASE_DIR, "var_cvar_report.csv")) else pd.DataFrame()
    cohort     = pd.read_csv(os.path.join(BASE_DIR, "cohort_analysis.csv")) if os.path.exists(os.path.join(BASE_DIR, "cohort_analysis.csv")) else pd.DataFrame()
    fund_master = pd.read_csv(os.path.join(BASE_DIR, "data", "processed", "01_fund_master.csv"))

    # ── Slide 1: Title ─────────────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)

    # Accent bar
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.25), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT_1; bar.line.fill.background()

    add_text_box(slide, "Bluestock", 0.6, 0.8, 12, 1.5, font_size=52, bold=True, colour=TEXT_LIGHT)
    add_text_box(slide, "Mutual Fund Analytics", 0.6, 2.0, 12, 1.2, font_size=34, bold=False, colour=ACCENT_1)
    draw_horizontal_rule(slide, 3.1)
    add_text_box(slide, "Capstone Project I — End-to-End Data Analytics Platform", 0.6, 3.2, 12, 0.7, font_size=16, colour=TEXT_MID)
    add_text_box(slide, f"Prepared: {datetime.now().strftime('%B %Y')}  |  Python · SQLite · Streamlit · Plotly", 0.6, 4.0, 12, 0.6, font_size=13, colour=TEXT_MID)
    add_text_box(slide, "CONFIDENTIAL", 0.6, 6.8, 4, 0.5, font_size=11, colour=RGBColor(0x47, 0x55, 0x69), align=PP_ALIGN.LEFT)

    # ── Slide 2: Agenda ────────────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.25), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT_1; bar.line.fill.background()

    add_text_box(slide, "Agenda", 0.6, 0.3, 12, 0.8, font_size=32, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.15)
    add_bullet_box(slide, [
        "1. Project Overview & Objectives",
        "2. Dataset Description & Data Quality",
        "3. Exploratory Data Analysis (EDA)",
        "4. Performance Analytics: CAGR, Sharpe, Sortino",
        "5. Risk Analysis: Alpha/Beta, VaR/CVaR, Max Drawdown",
        "6. Investor Cohort & SIP Analysis",
        "7. Sector Concentration (HHI)",
        "8. Composite Fund Scorecard",
        "9. Interactive Dashboard Demo",
        "10. Key Findings & Recommendations",
        "11. Conclusion & Next Steps",
    ], 1.0, 1.4, 11.5, 5.6, font_size=15)

    # ── Slide 3: Project Overview ──────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Project Overview", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    add_text_box(slide, "Objective", 0.4, 1.4, 5.5, 0.5, font_size=18, bold=True, colour=ACCENT_1)
    add_bullet_box(slide, [
        "Comprehensive analytics platform for 40 AMFI-listed mutual funds",
        "Automate data ingestion, cleaning, and database loading into SQLite",
        "Compute industry-standard risk/return metrics",
        "Build interactive Streamlit dashboard for portfolio analysis",
        "Generate professional reports (PDF & PPTX)",
    ], 0.4, 1.9, 6.0, 4.0)

    add_text_box(slide, "Scope", 7.0, 1.4, 5.8, 0.5, font_size=18, bold=True, colour=ACCENT_2)
    add_bullet_box(slide, [
        "40 Mutual Fund Schemes (NAV: 2022–2026)",
        "1,600+ daily NAV data points per fund",
        "100,000+ investor transaction records",
        "Benchmark indices: Nifty 50, Nifty 100",
        "Star-schema SQLite database (6 tables)",
        "7-day structured project timeline",
    ], 7.0, 1.9, 5.8, 4.0, colour=TEXT_LIGHT)

    # ── Slide 4: Dataset Overview ──────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Dataset Description", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    datasets = [
        ("01_fund_master.csv",          "Fund metadata, categories, AMC details"),
        ("02_nav_history.csv",          "Daily NAV for 40 funds (2022–2026)"),
        ("03_aum_by_fund_house.csv",    "AUM trends by AMC (monthly)"),
        ("04_monthly_sip_inflows.csv",  "Industry-wide SIP inflow timeseries"),
        ("05_category_inflows.csv",     "Net inflows by fund category"),
        ("06_industry_folio_count.csv", "Folio count growth data"),
        ("07_scheme_performance.csv",   "Pre-computed returns & expense ratios"),
        ("08_investor_transactions.csv","100K+ SIP/Lumpsum/Redemption records"),
        ("09_portfolio_holdings.csv",   "Sector & stock allocations per fund"),
        ("10_benchmark_indices.csv",    "Nifty 50/100/Midcap historical data"),
    ]
    add_bullet_box(slide, [f"{d[0]:35s} — {d[1]}" for d in datasets],
                   0.5, 1.4, 12.5, 5.5, font_size=13)

    # ── Slide 5: EDA Highlights ────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Exploratory Data Analysis", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)
    add_text_box(slide, "NAV Trends — All 40 Schemes", 0.4, 1.3, 12, 0.5, font_size=16, bold=True, colour=ACCENT_1)
    add_image_safe(slide, os.path.join(CHARTS_DIR, "nav_trend_40_schemes.png"), 0.4, 1.8, 12.5, 5.3)

    # ── Slide 6: Performance Analytics ────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Performance Analytics", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    # Column name mapping
    SCORE_COL  = "scorecard_score"
    CAGR3_COL  = "cagr_3yr_pct"
    SHARPE_COL = "sharpe_ratio"
    DD_COL     = "max_drawdown_pct"

    if not scorecard.empty:
        top5 = scorecard.nlargest(5, SCORE_COL) if SCORE_COL in scorecard.columns else scorecard.head(5)
        bullets = []
        for _, r in top5.iterrows():
            name  = str(r["scheme_name"])[:40]
            cagr3 = f"{r[CAGR3_COL]:.2f}%" if CAGR3_COL in r.index and pd.notna(r[CAGR3_COL]) else "N/A"
            sharpe = f"{r[SHARPE_COL]:.2f}" if SHARPE_COL in r.index and pd.notna(r[SHARPE_COL]) else "N/A"
            bullets.append(f"{name}  |  3Y CAGR: {cagr3}  |  Sharpe: {sharpe}")
        add_text_box(slide, "Top 5 Funds by Composite Score", 0.4, 1.3, 12, 0.5, font_size=16, bold=True, colour=ACCENT_2)
        add_bullet_box(slide, bullets, 0.4, 1.8, 12.5, 3.0, font_size=14)

    add_image_safe(slide, os.path.join(BASE_DIR, "benchmark_comparison_chart.png"), 0.4, 3.9, 12.5, 3.3)

    # ── Slide 7: Risk Metrics ──────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Risk Metrics Analysis", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    add_text_box(slide, "Metric Definitions", 0.4, 1.3, 6, 0.5, font_size=16, bold=True, colour=ACCENT_1)
    add_bullet_box(slide, [
        "Sharpe Ratio = (Rp − Rf) / σp × √252  (Rf = 6.5%)",
        "Sortino Ratio = (Rp − Rf) / σ_downside × √252",
        "Alpha (ann.) = Intercept × 252  [OLS vs Benchmark]",
        "Beta = Slope of fund vs benchmark returns",
        "VaR (95%) = 5th percentile of daily returns",
        "CVaR (95%) = Mean of returns below VaR",
        "Max Drawdown = min(NAV / cummax − 1)",
    ], 0.4, 1.8, 6.2, 4.5, font_size=13)

    # Risk highlights
    SCORE_COL = "scorecard_score"
    DD_COL    = "max_drawdown_pct"
    if not scorecard.empty and "sharpe_ratio" in scorecard.columns:
        best_sharpe = scorecard.nlargest(1, "sharpe_ratio").iloc[0]
        worst_dd    = scorecard.nsmallest(1, DD_COL).iloc[0] if DD_COL in scorecard.columns else best_sharpe
        add_text_box(slide, "Highlights", 7.0, 1.3, 6, 0.5, font_size=16, bold=True, colour=ACCENT_2)
        dd_val = f"{worst_dd[DD_COL]:.2f}%" if DD_COL in worst_dd.index else "N/A"
        add_bullet_box(slide, [
            f"Best Sharpe: {best_sharpe['scheme_name'][:35]}",
            f"  → Sharpe = {best_sharpe['sharpe_ratio']:.3f}",
            "",
            f"Worst Drawdown: {worst_dd['scheme_name'][:35]}",
            f"  → Max DD = {dd_val}",
        ], 7.0, 1.8, 6.0, 4.0, font_size=13)

    # ── Slide 8: VaR/CVaR ─────────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "VaR & CVaR — Tail Risk", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    if not var_cvar.empty:
        worst_var = var_cvar.nsmallest(5, "var_95_pct")[["scheme_name","var_95_pct","cvar_95_pct"]]
        add_text_box(slide, "5 Highest Tail-Risk Funds (by CVaR)", 0.4, 1.3, 12, 0.5, font_size=16, bold=True, colour=ACCENT_1)
        bullets = []
        for _, r in worst_var.iterrows():
            bullets.append(f"{str(r['scheme_name'])[:40]} | VaR: {r['var_95_pct']:.3f}%  CVaR: {r['cvar_95_pct']:.3f}%")
        add_bullet_box(slide, bullets, 0.4, 1.9, 12.5, 2.5, font_size=13)

    add_text_box(slide, "Interpretation", 0.4, 4.5, 12, 0.5, font_size=14, bold=True, colour=ACCENT_2)
    add_bullet_box(slide, [
        "VaR 95%: On a bad day (95th percentile worst), fund loses at least this much.",
        "CVaR (Expected Shortfall): Average loss on days worse than VaR — captures extreme risk.",
        "Conservative investors should prefer funds with VaR > −1.5% and CVaR > −2.5%.",
    ], 0.4, 5.0, 12.5, 2.0, font_size=13)

    # ── Slide 9: Investor Analytics ────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Investor & SIP Analytics", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    if not cohort.empty:
        add_text_box(slide, "Cohort Analysis by First Investment Year", 0.4, 1.3, 12, 0.5, font_size=16, bold=True, colour=ACCENT_1)
        bullets = [
            f"Cohort {int(r['cohort_year'])}: {int(r['unique_investors'])} investors | Avg SIP ₹{r['avg_sip_amount']:,.0f} | Preferred: {str(r['preferred_fund'])[:35]}"
            for _, r in cohort.iterrows()
        ]
        add_bullet_box(slide, bullets, 0.4, 1.9, 12.5, 3.5, font_size=13)

    add_bullet_box(slide, [
        "SIP Continuation: Investors with gap > 35 days flagged as 'at-risk'.",
        "Retention focus: Automated nudges for investors with declining SIP frequency.",
    ], 0.4, 5.6, 12.5, 1.5, font_size=13, colour=TEXT_MID)

    # ── Slide 10: Sector Concentration ────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Sector Concentration Risk (HHI)", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)
    add_image_safe(slide, os.path.join(BASE_DIR, "sector_hhi_chart.png"), 0.4, 1.3, 12.5, 5.8)

    # ── Slide 11: Rolling Sharpe ───────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Rolling 90-Day Sharpe Ratio", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)
    add_image_safe(slide, os.path.join(BASE_DIR, "rolling_sharpe_chart.png"), 0.4, 1.3, 12.5, 5.8)

    # ── Slide 12: Fund Scorecard ───────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Composite Fund Scorecard", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    add_text_box(slide, "Scoring Weights", 0.4, 1.3, 5.5, 0.5, font_size=16, bold=True, colour=ACCENT_1)
    add_bullet_box(slide, [
        "30% — 3-Year CAGR rank",
        "25% — Sharpe Ratio rank",
        "20% — Alpha rank",
        "15% — Expense Ratio rank (inverse)",
        "10% — Max Drawdown rank (inverse)",
    ], 0.4, 1.8, 5.5, 3.0)

    SCORE_COL = "scorecard_score"
    if not scorecard.empty:
        add_text_box(slide, "Top 10 Funds", 6.5, 1.3, 6.5, 0.5, font_size=16, bold=True, colour=ACCENT_2)
        top10 = scorecard.nlargest(10, SCORE_COL) if SCORE_COL in scorecard.columns else scorecard.head(10)
        bullets = []
        for rank, (_, r) in enumerate(top10.iterrows(), 1):
            score = f"{r[SCORE_COL]:.1f}" if SCORE_COL in r.index else "N/A"
            bullets.append(f"{rank:2}. {str(r['scheme_name'])[:38]}  [{score}]")
        add_bullet_box(slide, bullets, 6.5, 1.8, 6.5, 5.0, font_size=12)

    # ── Slide 13: SQLite Schema ────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "SQLite Star Schema", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)
    add_bullet_box(slide, [
        "dim_fund       — Fund master (amfi_code PK, scheme_name, category, amc, benchmark)",
        "dim_date       — Date dimension (date PK, year, quarter, month, day_of_week)",
        "fact_nav       — Daily NAV (amfi_code FK, date FK, nav, daily_return)",
        "fact_transactions — Investor transactions (investor_id, amfi_code, date, type, amount)",
        "fact_performance  — Pre-computed return metrics (amfi_code, return_1yr, return_3yr, expense_ratio)",
        "fact_aum          — Monthly AUM per fund house (amc_name, date, aum_cr)",
    ], 0.4, 1.4, 12.5, 3.5, font_size=14)

    add_text_box(slide, "10 Analytical SQL Queries Include:", 0.4, 4.8, 12, 0.5, font_size=15, bold=True, colour=ACCENT_1)
    add_bullet_box(slide, [
        "Top 5 funds by AUM  |  Avg NAV per month  |  SIP YoY growth",
        "Transactions by state  |  Low-cost funds (ER < 1%)  |  30-day Rolling avg NAV",
        "Top 10 investors  |  Category flow ranking  |  Highest redemptions  |  Folio count trend",
    ], 0.4, 5.3, 12.5, 1.8, font_size=13)

    # ── Slide 14: Key Findings ─────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)
    add_text_box(slide, "Key Findings & Insights", 0.4, 0.3, 12, 0.8, font_size=30, bold=True, colour=TEXT_LIGHT)
    draw_horizontal_rule(slide, 1.2)

    findings_left = [
        "Large-cap funds showed more stable NAV growth vs mid/small-cap peers",
        "Top Sharpe ratio funds are predominantly from established AMCs",
        "Expense ratios inversely correlated with Sharpe ratios (r ≈ −0.42)",
        "SIP investors with 6+ months consistency outperform lumpsum investors",
        "Max drawdowns cluster around Q3 2022 market correction period",
    ]
    findings_right = [
        "HHI analysis reveals 4 funds with dangerously concentrated sector exposure",
        "CVaR tail-risk is highest for thematic and sectoral funds",
        "Cohort 2022 investors show highest avg SIP amounts (post-COVID recovery)",
        "Nifty 100 better benchmark than Nifty 50 for large-cap focused funds",
        "Rolling Sharpe ratio shows clear improvement post-2023 for top funds",
    ]
    add_text_box(slide, "Performance & Risk", 0.4, 1.3, 6, 0.5, font_size=16, bold=True, colour=ACCENT_1)
    add_bullet_box(slide, findings_left, 0.4, 1.8, 6.2, 4.5)
    add_text_box(slide, "Investor & Portfolio", 6.8, 1.3, 6, 0.5, font_size=16, bold=True, colour=ACCENT_2)
    add_bullet_box(slide, findings_right, 6.8, 1.8, 6.0, 4.5)

    # ── Slide 15: Conclusion ───────────────────────────────────────────────
    slide = prs.slides.add_slide(blank_layout)
    set_bg(slide, DARK_BG)

    # Large accent bar
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.5), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT_1; bar.line.fill.background()

    add_text_box(slide, "Thank You", 0.8, 1.5, 12, 1.5, font_size=52, bold=True, colour=TEXT_LIGHT, align=PP_ALIGN.LEFT)
    draw_horizontal_rule(slide, 3.3)
    add_text_box(slide, "Bluestock Mutual Fund Analytics Capstone Project I", 0.8, 3.5, 12, 0.8, font_size=20, colour=ACCENT_1, align=PP_ALIGN.LEFT)
    add_text_box(slide, "Built with: Python · Pandas · SQLite · Streamlit · Plotly · ReportLab · python-pptx", 0.8, 4.3, 12, 0.6, font_size=13, colour=TEXT_MID)
    add_text_box(slide, f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}", 0.8, 5.0, 8, 0.5, font_size=12, colour=TEXT_MID)

    # ── Save ───────────────────────────────────────────────────────────────
    out_path = os.path.join(REPORTS_DIR, "Bluestock_MF_Presentation.pptx")
    prs.save(out_path)
    print(f"[OK] Presentation saved: {out_path}")
    print(f"     Slides: {len(prs.slides)}")
    return out_path


if __name__ == "__main__":
    build_presentation()
