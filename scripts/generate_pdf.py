"""
Bluestock MF Capstone — Final Report PDF Generator
Day 7 Deliverable: Professional multi-page PDF using ReportLab.
"""
import os
import pandas as pd
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, Image, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame

# ─── Paths ───────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHARTS_DIR  = os.path.join(BASE_DIR, "charts")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# ─── Colour Palette ──────────────────────────────────────────────────────────
NAVY        = colors.HexColor("#0F172A")
BLUE        = colors.HexColor("#3B82F6")
GREEN       = colors.HexColor("#22C55E")
LIGHT_GREY  = colors.HexColor("#E2E8F0")
MID_GREY    = colors.HexColor("#94A3B8")
DARK_GREY   = colors.HexColor("#1E293B")
WHITE       = colors.white
AMBER       = colors.HexColor("#F59E0B")

PAGE_W, PAGE_H = A4


# ─── Custom Styles ───────────────────────────────────────────────────────────
def get_styles():
    base = getSampleStyleSheet()

    styles = {
        "cover_title": ParagraphStyle(
            "cover_title", fontSize=36, fontName="Helvetica-Bold",
            textColor=WHITE, leading=44, alignment=TA_LEFT, spaceAfter=8
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", fontSize=18, fontName="Helvetica",
            textColor=BLUE, leading=24, alignment=TA_LEFT, spaceAfter=6
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta", fontSize=11, fontName="Helvetica",
            textColor=MID_GREY, leading=16, alignment=TA_LEFT
        ),
        "h1": ParagraphStyle(
            "h1", fontSize=20, fontName="Helvetica-Bold",
            textColor=NAVY, leading=26, spaceBefore=18, spaceAfter=8,
            borderPad=4
        ),
        "h2": ParagraphStyle(
            "h2", fontSize=15, fontName="Helvetica-Bold",
            textColor=BLUE, leading=20, spaceBefore=12, spaceAfter=6
        ),
        "h3": ParagraphStyle(
            "h3", fontSize=12, fontName="Helvetica-Bold",
            textColor=DARK_GREY, leading=16, spaceBefore=8, spaceAfter=4
        ),
        "body": ParagraphStyle(
            "body", fontSize=10, fontName="Helvetica",
            textColor=colors.HexColor("#1E293B"), leading=15,
            alignment=TA_JUSTIFY, spaceAfter=6
        ),
        "bullet": ParagraphStyle(
            "bullet", fontSize=10, fontName="Helvetica",
            textColor=colors.HexColor("#1E293B"), leading=15,
            leftIndent=20, bulletIndent=10, spaceAfter=3
        ),
        "caption": ParagraphStyle(
            "caption", fontSize=9, fontName="Helvetica-Oblique",
            textColor=MID_GREY, alignment=TA_CENTER, spaceAfter=10
        ),
        "table_header": ParagraphStyle(
            "table_header", fontSize=9, fontName="Helvetica-Bold",
            textColor=WHITE, alignment=TA_CENTER
        ),
        "table_cell": ParagraphStyle(
            "table_cell", fontSize=8.5, fontName="Helvetica",
            textColor=DARK_GREY, alignment=TA_CENTER
        ),
        "footer": ParagraphStyle(
            "footer", fontSize=8, fontName="Helvetica",
            textColor=MID_GREY, alignment=TA_CENTER
        ),
        "highlight": ParagraphStyle(
            "highlight", fontSize=11, fontName="Helvetica-Bold",
            textColor=BLUE, leading=15, spaceBefore=6, spaceAfter=6
        ),
    }
    return styles


# ─── Header / Footer Callbacks ────────────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    # Header bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - 0.6 * inch, PAGE_W, 0.6 * inch, fill=1, stroke=0)
    canvas.setFillColor(BLUE)
    canvas.rect(0, PAGE_H - 0.64 * inch, PAGE_W, 0.04 * inch, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.setFillColor(WHITE)
    canvas.drawString(0.5 * inch, PAGE_H - 0.42 * inch, "Bluestock Mutual Fund Analytics — Capstone Project I")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(PAGE_W - 0.5 * inch, PAGE_H - 0.42 * inch,
                           datetime.now().strftime("%B %Y"))

    # Footer
    canvas.setFillColor(LIGHT_GREY)
    canvas.rect(0, 0, PAGE_W, 0.45 * inch, fill=1, stroke=0)
    canvas.setFillColor(NAVY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(0.5 * inch, 0.18 * inch, "CONFIDENTIAL — For Academic Use Only")
    canvas.drawRightString(PAGE_W - 0.5 * inch, 0.18 * inch, f"Page {doc.page}")
    canvas.restoreState()


def on_first_page(canvas, doc):
    """Blank header/footer for cover page."""
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    # Left accent strip
    canvas.setFillColor(BLUE)
    canvas.rect(0, 0, 0.3 * inch, PAGE_H, fill=1, stroke=0)
    canvas.restoreState()


# ─── Helper: safe image ───────────────────────────────────────────────────────
def safe_img(path, width=6 * inch, height=3.5 * inch):
    if os.path.exists(path):
        return Image(path, width=width, height=height)
    return Spacer(1, 0.2 * inch)


# ─── Helper: styled table ─────────────────────────────────────────────────────
def styled_table(headers, rows, col_widths=None):
    s = get_styles()
    header_row = [Paragraph(h, s["table_header"]) for h in headers]
    data = [header_row]
    for row in rows:
        data.append([Paragraph(str(cell), s["table_cell"]) for cell in row])

    tbl = Table(data, colWidths=col_widths)
    style = TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0),  NAVY),
        ("TEXTCOLOR",   (0, 0), (-1, 0),  WHITE),
        ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0),  9),
        ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), WHITE]),
        ("GRID",        (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0,0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",(0, 0), (-1, -1), 6),
    ])
    tbl.setStyle(style)
    return tbl


# ─── Build Report ─────────────────────────────────────────────────────────────
def build_report():
    out_path = os.path.join(REPORTS_DIR, "Bluestock_MF_Final_Report.pdf")
    s = get_styles()

    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        topMargin=0.9 * inch,
        bottomMargin=0.7 * inch,
        title="Bluestock Mutual Fund Analytics — Final Report",
        author="Bluestock Capstone Team",
    )

    story = []

    # ── Load Data ─────────────────────────────────────────────────────────────
    def load(fname, subdir=""):
        path = os.path.join(BASE_DIR, subdir, fname) if subdir else os.path.join(BASE_DIR, fname)
        if os.path.exists(path):
            return pd.read_csv(path)
        return pd.DataFrame()

    scorecard  = load("fund_scorecard.csv")
    alpha_beta = load("alpha_beta.csv")
    var_cvar   = load("var_cvar_report.csv")
    cohort     = load("cohort_analysis.csv")
    hhi        = load("sector_hhi.csv")
    sip_cont   = load("sip_continuity.csv")
    fund_master= load("01_fund_master.csv", "data/processed")
    perf       = load("07_scheme_performance.csv", "data/processed")

    # ════════════════════════════════════════════════════════════════════════
    # COVER PAGE  (uses on_first_page — no header/footer)
    # ════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 2.2 * inch))
    story.append(Paragraph("Bluestock", s["cover_title"]))
    story.append(Paragraph("Mutual Fund Analytics", s["cover_sub"]))
    story.append(HRFlowable(width="100%", thickness=2, color=BLUE, spaceAfter=14))
    story.append(Paragraph("Capstone Project I — Final Report", s["cover_meta"]))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph(
        "End-to-End Mutual Fund Intelligence Platform<br/>"
        "Data Engineering · Risk Analytics · Interactive Dashboard",
        s["cover_meta"]
    ))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}", s["cover_meta"]))
    story.append(Paragraph("Python · Pandas · SQLite · Streamlit · Plotly · ReportLab", s["cover_meta"]))
    story.append(PageBreak())

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 1: EXECUTIVE SUMMARY
    # ════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("1. Executive Summary", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))
    story.append(Paragraph(
        "This report presents the complete findings of the Bluestock Mutual Fund Analytics Capstone Project. "
        "The project delivers an end-to-end data analytics platform covering 40 AMFI-listed mutual fund schemes "
        "spanning January 2022 to June 2026. It encompasses data ingestion and cleaning, a SQLite star-schema "
        "database, industry-standard performance and risk metrics, investor behaviour analysis, and an interactive "
        "Streamlit dashboard for portfolio intelligence.", s["body"]
    ))
    story.append(Spacer(1, 0.1 * inch))

    kpi_data = []
    SCORE_COL = "scorecard_score"
    CAGR3_COL = "cagr_3yr_pct"
    DD_COL    = "max_drawdown_pct"
    ER_COL    = "expense_ratio_pct"

    if not scorecard.empty:
        best = scorecard.nlargest(1, SCORE_COL).iloc[0] if SCORE_COL in scorecard.columns else scorecard.iloc[0]
        kpi_data = [
            ["Metric", "Value"],
            ["Total Fund Schemes Analysed", "40"],
            ["NAV History Period", "Jan 2022 – Jun 2026 (~1,608 trading days)"],
            ["Best Fund (Composite Score)", str(best.get("scheme_name","N/A"))[:45]],
            ["Best 3-Yr CAGR", f"{scorecard[CAGR3_COL].max():.2f}%" if CAGR3_COL in scorecard.columns else "N/A"],
            ["Best Sharpe Ratio", f"{scorecard['sharpe_ratio'].max():.3f}" if "sharpe_ratio" in scorecard.columns else "N/A"],
            ["Worst Max Drawdown", f"{scorecard[DD_COL].min():.2f}%" if DD_COL in scorecard.columns else "N/A"],
            ["Risk-Free Rate Used", "6.5% (RBI Repo Rate Proxy)"],
            ["Database Tables", "6 (dim_fund, dim_date, fact_nav, fact_transactions, fact_performance, fact_aum)"],
        ]
    else:
        kpi_data = [["Metric", "Value"], ["Status", "Scorecard data not found — run pipeline first."]]

    story.append(styled_table(kpi_data[0], kpi_data[1:], col_widths=[3.2 * inch, 3.8 * inch]))
    story.append(Spacer(1, 0.2 * inch))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 2: DATASET & DATA QUALITY
    # ════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("2. Dataset Description & Data Quality", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))
    story.append(Paragraph(
        "Ten raw CSV datasets were sourced from AMFI India and processed through a structured ETL pipeline. "
        "The pipeline performs date parsing, forward-fill for NAV holidays, deduplication, "
        "amount validation, and KYC status standardisation.", s["body"]
    ))

    ds_rows = [
        ["01_fund_master.csv",          "40",      "Fund metadata, AMC, category, benchmark"],
        ["02_nav_history.csv",          "~64,320", "Daily NAV — 40 funds × 1,608 days"],
        ["03_aum_by_fund_house.csv",    "~100",    "Monthly AUM by AMC"],
        ["04_monthly_sip_inflows.csv",  "~60",     "Industry SIP inflow timeseries"],
        ["05_category_inflows.csv",     "~300",    "Net flows by category/month"],
        ["06_industry_folio_count.csv", "~60",     "Folio count growth"],
        ["07_scheme_performance.csv",   "40",      "Pre-computed returns & expense ratios"],
        ["08_investor_transactions.csv","100,000+","SIP / Lumpsum / Redemption records"],
        ["09_portfolio_holdings.csv",   "~400",    "Stock-level sector allocations"],
        ["10_benchmark_indices.csv",    "~1,600",  "Nifty 50, 100, Midcap 150 daily prices"],
    ]
    story.append(styled_table(
        ["File", "Rows (approx.)", "Description"], ds_rows,
        col_widths=[2.5 * inch, 1.4 * inch, 3.1 * inch]
    ))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph(
        "<b>Cleaning steps applied:</b> (1) Date parsing → datetime64. "
        "(2) Forward-fill missing NAV for weekends/holidays. "
        "(3) Deduplication on (amfi_code, date). "
        "(4) Amount > 0 validation for transactions. "
        "(5) Expense ratio bounds check (0.1% – 2.5%). "
        "(6) KYC status standardisation to {VERIFIED, PENDING, REJECTED}.", s["body"]
    ))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 3: DATABASE SCHEMA
    # ════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("3. SQLite Star Schema", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))
    story.append(Paragraph(
        "A star schema with two dimension tables and four fact tables was designed in SQLite for "
        "structured analytical querying. The schema supports efficient joins on amfi_code and date keys.", s["body"]
    ))
    schema_rows = [
        ["dim_fund",          "amfi_code (PK)", "scheme_name, category, amc_name, benchmark, expense_ratio"],
        ["dim_date",          "date (PK)",      "year, quarter, month, day_of_week, is_month_end"],
        ["fact_nav",          "amfi_code+date", "nav, daily_return"],
        ["fact_transactions", "txn_id (PK)",    "investor_id, amfi_code, date, transaction_type, amount_inr"],
        ["fact_performance",  "amfi_code (PK)", "return_1yr, return_3yr, return_5yr, expense_ratio_pct"],
        ["fact_aum",          "amc_name+date",  "aum_cr (Assets Under Management in crores)"],
    ]
    story.append(styled_table(
        ["Table", "Primary Key", "Key Columns"], schema_rows,
        col_widths=[1.8 * inch, 1.6 * inch, 3.6 * inch]
    ))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 4: PERFORMANCE ANALYTICS
    # ════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("4. Performance Analytics", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))

    story.append(Paragraph("4.1  CAGR Analysis", s["h2"]))
    story.append(Paragraph(
        "Compound Annual Growth Rate (CAGR) = (NAV_end / NAV_start)^(1/n) − 1, "
        "computed for 1-year, 3-year, and 5-year horizons for all 40 funds. "
        "5-year values use the full 4.4-year history available (2022–2026) as a proxy.", s["body"]
    ))

    if not scorecard.empty:
        cagr_cols_avail = [c for c in [CAGR3_COL, "cagr_1yr_pct", "cagr_5yr_proxy_pct"] if c in scorecard.columns]
        top10_cagr = scorecard.nlargest(10, CAGR3_COL) if CAGR3_COL in scorecard.columns else scorecard.head(10)
        cagr_rows = []
        for _, r in top10_cagr.iterrows():
            row_vals = [str(r["scheme_name"])[:45]]
            for c in ["cagr_1yr_pct", CAGR3_COL, "cagr_5yr_proxy_pct"]:
                if c in r.index and pd.notna(r[c]):
                    row_vals.append(f"{r[c]:.2f}%")
                else:
                    row_vals.append("N/A")
            cagr_rows.append(row_vals)
        headers = ["Fund Name", "1-Yr CAGR", "3-Yr CAGR", "5-Yr CAGR (Proxy)"]
        story.append(styled_table(headers, cagr_rows, col_widths=[3.2*inch, 1.2*inch, 1.2*inch, 1.4*inch]))

    story.append(Paragraph("4.2  Sharpe & Sortino Ratios", s["h2"]))
    story.append(Paragraph(
        "Sharpe Ratio = (Rp − Rf) / σp × √252, where Rf = 6.5% (annualised RBI repo rate proxy). "
        "Sortino Ratio uses only downside deviation (σ_downside = std of negative daily returns). "
        "A Sharpe > 1.0 indicates strong risk-adjusted performance.", s["body"]
    ))

    if not scorecard.empty and "sharpe_ratio" in scorecard.columns:
        top_sharpe = scorecard.nlargest(10, "sharpe_ratio")
        s_rows = []
        for _, r in top_sharpe.iterrows():
            s_rows.append([
                str(r["scheme_name"])[:40],
                f"{r['sharpe_ratio']:.4f}" if pd.notna(r.get("sharpe_ratio")) else "N/A",
                f"{r['sortino_ratio']:.4f}" if pd.notna(r.get("sortino_ratio")) else "N/A",
            ])
        story.append(styled_table(
            ["Fund Name", "Sharpe Ratio", "Sortino Ratio"], s_rows,
            col_widths=[4.0*inch, 1.5*inch, 1.5*inch]
        ))

    story.append(Paragraph("4.3  Alpha & Beta (OLS Regression)", s["h2"]))
    story.append(Paragraph(
        "OLS regression of daily fund returns on benchmark (Nifty 100) returns via scipy.stats.linregress. "
        "Alpha (annualised) = intercept × 252. Beta = slope coefficient.", s["body"]
    ))
    if not alpha_beta.empty:
        ab_cols = [c for c in ["scheme_name","alpha_annualised","beta","r_squared"] if c in alpha_beta.columns]
        ab_rows = [[str(r.get("scheme_name",""))[:40]] + [f"{r.get(c, 'N/A'):.4f}" if isinstance(r.get(c), float) else "N/A" for c in ab_cols[1:]] for _, r in alpha_beta.head(10).iterrows()]
        story.append(styled_table(["Fund Name","Alpha (Ann.)","Beta","R²"], ab_rows, col_widths=[3.8*inch,1.4*inch,1.2*inch,1.0*inch]))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 5: RISK ANALYTICS
    # ════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("5. Advanced Risk Analytics", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))

    story.append(Paragraph("5.1  Maximum Drawdown", s["h2"]))
    story.append(Paragraph(
        "Max Drawdown = min(NAV_t / running_max(NAV) − 1). "
        "Measures the worst peak-to-trough loss experienced. "
        "Lower (more negative) values indicate higher loss potential.", s["body"]
    ))
    if not scorecard.empty and DD_COL in scorecard.columns:
        worst_dd = scorecard.nsmallest(10, DD_COL)[["scheme_name", DD_COL]]
        dd_rows = [[str(r["scheme_name"])[:45], f"{r[DD_COL]:.2f}%"] for _, r in worst_dd.iterrows()]
        story.append(styled_table(["Fund Name","Max Drawdown"], dd_rows, col_widths=[4.5*inch, 2.0*inch]))

    story.append(Paragraph("5.2  VaR & CVaR (95% Confidence)", s["h2"]))
    story.append(Paragraph(
        "Historical VaR (95%) = 5th percentile of daily return distribution. "
        "Conditional VaR (CVaR / Expected Shortfall) = average of returns below VaR threshold, "
        "representing the expected loss in worst-case scenarios.", s["body"]
    ))
    if not var_cvar.empty:
        vc_rows = [[str(r["scheme_name"])[:40], f"{r['var_95_pct']:.3f}%", f"{r['cvar_95_pct']:.3f}%"]
                   for _, r in var_cvar.nsmallest(10,"cvar_95_pct").iterrows()]
        story.append(styled_table(["Fund Name","VaR 95%","CVaR 95%"], vc_rows, col_widths=[4.0*inch,1.5*inch,1.5*inch]))

    story.append(Paragraph("5.3  Sector Concentration (HHI)", s["h2"]))
    story.append(Paragraph(
        "Herfindahl-Hirschman Index (HHI) = Σ(sector_weight²). "
        "HHI → 10,000 means single-sector concentration. "
        "HHI < 1,500 indicates well-diversified portfolio.", s["body"]
    ))
    if not hhi.empty:
        hhi_rows = [[str(r["scheme_name"])[:40], f"{r['sector_hhi']:.2f}"] for _, r in hhi.head(10).iterrows()]
        story.append(styled_table(["Fund Name","Sector HHI"], hhi_rows, col_widths=[4.5*inch, 2.0*inch]))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 6: INVESTOR ANALYSIS
    # ════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("6. Investor & SIP Analysis", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))

    story.append(Paragraph("6.1  Cohort Analysis", s["h2"]))
    story.append(Paragraph(
        "Investors segmented by year of first investment (cohort year). "
        "Metrics computed per cohort: unique investor count, average SIP amount, "
        "total amount invested, and preferred fund.", s["body"]
    ))
    if not cohort.empty:
        c_rows = [[
            str(int(r["cohort_year"])),
            f"{int(r['unique_investors']):,}",
            f"₹{r['avg_sip_amount']:,.0f}",
            f"₹{r['total_amount_invested']/1e7:.2f} Cr",
            str(r.get("preferred_fund","N/A"))[:35]
        ] for _, r in cohort.iterrows()]
        story.append(styled_table(
            ["Cohort Year","Investors","Avg SIP","Total Invested","Preferred Fund"],
            c_rows,
            col_widths=[1.1*inch, 1.0*inch, 1.0*inch, 1.2*inch, 2.7*inch]
        ))

    story.append(Paragraph("6.2  SIP Continuation Analysis", s["h2"]))
    story.append(Paragraph(
        "Investors with 6+ SIP transactions analysed for continuation patterns. "
        "Investors with a gap > 35 days between consecutive SIPs are flagged as 'at-risk' "
        "for potential discontinuation.", s["body"]
    ))
    if not sip_cont.empty:
        at_risk_count  = sip_cont["at_risk_flag"].sum()
        total_eligible = len(sip_cont)
        retention_rate = (1 - at_risk_count / total_eligible) * 100 if total_eligible > 0 else 0
        story.append(Paragraph(
            f"• Eligible investors (6+ SIPs): <b>{total_eligible:,}</b><br/>"
            f"• At-risk investors (gap > 35 days): <b>{int(at_risk_count):,}</b><br/>"
            f"• Estimated SIP retention rate: <b>{retention_rate:.1f}%</b>",
            s["body"]
        ))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 7: FUND SCORECARD
    # ════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("7. Composite Fund Scorecard", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))
    story.append(Paragraph(
        "Each of the 40 funds is ranked on five metrics and a composite score (0–100) is computed "
        "using the following weights:", s["body"]
    ))
    weight_rows = [
        ["3-Year CAGR",       "30%", "Higher is better"],
        ["Sharpe Ratio",      "25%", "Higher is better"],
        ["Alpha (Annualised)","20%", "Higher is better"],
        ["Expense Ratio",     "15%", "Lower is better (inverse rank)"],
        ["Max Drawdown",      "10%", "Less negative is better (inverse rank)"],
    ]
    story.append(styled_table(["Metric","Weight","Direction"], weight_rows, col_widths=[2.2*inch,1.0*inch,3.8*inch]))

    story.append(Spacer(1, 0.15*inch))
    story.append(Paragraph("Top 20 Funds by Composite Score:", s["h2"]))
    if not scorecard.empty:
        sc_cols_avail = [c for c in ["scheme_name", SCORE_COL, CAGR3_COL, "sharpe_ratio", DD_COL, ER_COL] if c in scorecard.columns]
        top20 = scorecard.nlargest(20, SCORE_COL) if SCORE_COL in scorecard.columns else scorecard.head(20)
        sc_rows = []
        for rank, (_, r) in enumerate(top20.iterrows(), 1):
            row = [str(rank), str(r["scheme_name"])[:38]]
            for c in [SCORE_COL, CAGR3_COL, "sharpe_ratio", DD_COL, ER_COL]:
                if c not in r.index or pd.isna(r[c]):
                    row.append("N/A")
                else:
                    row.append(f"{r[c]:.2f}")
            sc_rows.append(row)
        story.append(styled_table(
            ["#","Fund Name","Score","3Y CAGR%","Sharpe","Max DD%","ER%"],
            sc_rows,
            col_widths=[0.3*inch, 3.0*inch, 0.7*inch, 0.85*inch, 0.75*inch, 0.85*inch, 0.6*inch]
        ))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 8: CHARTS
    # ════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("8. Key Charts & Visualisations", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=10))

    charts = [
        (os.path.join(CHARTS_DIR, "nav_trend_40_schemes.png"),         "Fig 1: NAV Trend — All 40 Schemes (Indexed to Jan 2022)"),
        (os.path.join(BASE_DIR,   "benchmark_comparison_chart.png"),   "Fig 2: Top 5 Funds vs Nifty 50 & Nifty 100 (Benchmark Comparison)"),
        (os.path.join(BASE_DIR,   "rolling_sharpe_chart.png"),         "Fig 3: Rolling 90-Day Sharpe Ratio for Top 5 Funds"),
        (os.path.join(BASE_DIR,   "sector_hhi_chart.png"),             "Fig 4: Sector Concentration HHI — Fund-level"),
        (os.path.join(CHARTS_DIR, "08_nav_return_correlation.png"),    "Fig 5: NAV Return Correlation Heatmap (40 Funds)"),
    ]
    for img_path, caption in charts:
        img = safe_img(img_path, width=6.5*inch, height=3.6*inch)
        story.append(KeepTogether([img, Paragraph(caption, s["caption"]), Spacer(1, 0.1*inch)]))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 9: RECOMMENDATIONS
    # ════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("9. Recommendations", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))

    story.append(Paragraph("Conservative Investors (Low Risk Tolerance):", s["h2"]))
    story.append(Paragraph(
        "Prioritise funds with Max Drawdown > −15%, CVaR > −2.5%, and Sharpe > 0.8. "
        "Prefer large-cap and balanced advantage funds with expense ratio < 1%.", s["body"]
    ))

    story.append(Paragraph("Moderate Investors (Balanced Profile):", s["h2"]))
    story.append(Paragraph(
        "Target funds with composite score > 60, 3-year CAGR > 12%, and Sortino > 1.0. "
        "Avoid funds with HHI > 3000 (high sector concentration).", s["body"]
    ))

    story.append(Paragraph("Aggressive Investors (High Risk Appetite):", s["h2"]))
    story.append(Paragraph(
        "Focus on top composite score funds. Accept higher drawdowns for higher alpha. "
        "Consider rolling Sharpe trend — funds improving post-2023 show momentum.", s["body"]
    ))

    # ════════════════════════════════════════════════════════════════════════
    # SECTION 10: CONCLUSION
    # ════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("10. Conclusion", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE, spaceAfter=8))
    story.append(Paragraph(
        "This capstone project successfully delivered a complete end-to-end mutual fund analytics platform. "
        "The pipeline automates all stages from raw CSV ingestion through to SQLite loading, "
        "performance/risk computation, and professional reporting. "
        "The Streamlit dashboard provides fund managers and retail investors with an accessible, "
        "interactive interface to explore 40 funds across multiple analytical dimensions. "
        "Future enhancements may include real-time NAV ingestion via AMFI API, ML-based return "
        "forecasting using LSTM, and automated alert systems for SIP at-risk investors.", s["body"]
    ))
    story.append(Spacer(1, 0.4*inch))
    story.append(HRFlowable(width="100%", thickness=1, color=BLUE))
    story.append(Spacer(1, 0.15*inch))
    story.append(Paragraph(
        "Bluestock Mutual Fund Analytics · Capstone Project I · "
        f"{datetime.now().strftime('%B %Y')}",
        s["footer"]
    ))

    # ── Build PDF ─────────────────────────────────────────────────────────────
    doc.build(
        story,
        onFirstPage=on_first_page,
        onLaterPages=on_page,
    )
    print(f"[OK] PDF report saved: {out_path}")
    return out_path


if __name__ == "__main__":
    build_report()
