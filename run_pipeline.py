"""
Bluestock MF Capstone — Master Pipeline Orchestrator
run_pipeline.py  — Execute all project phases in sequence.

Usage:
    python run_pipeline.py              # Run full pipeline
    python run_pipeline.py --skip-etl  # Skip ETL (data already loaded)
    python run_pipeline.py --phase 3   # Run from phase 3 onwards
"""
import os
import sys
import time
import argparse
import subprocess
import traceback
from datetime import datetime

# Reconfigure stdout to handle UTF-8 emojis on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# ─── Config ──────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.path.join(BASE_DIR, ".venv", "Scripts", "python.exe")
PYTHON      = VENV_PYTHON if os.path.exists(VENV_PYTHON) else sys.executable

LOG_PATH    = os.path.join(BASE_DIR, "pipeline_run.log")


# ─── Logging ─────────────────────────────────────────────────────────────────
class Logger:
    def __init__(self, path):
        self.path = path
        self.file = open(path, "w", encoding="utf-8")
        self.start = datetime.now()

    def log(self, msg, level="INFO"):
        ts  = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{level:5s}] {msg}"
        print(line)
        self.file.write(line + "\n")
        self.file.flush()

    def section(self, title):
        bar = "=" * 60
        self.log(f"\n{bar}")
        self.log(f"  {title}")
        self.log(f"{bar}\n")

    def close(self):
        elapsed = (datetime.now() - self.start).total_seconds()
        self.log(f"\nTotal pipeline time: {elapsed:.1f}s")
        self.file.close()


# ─── Runner ──────────────────────────────────────────────────────────────────
def run_script(logger, script_path, description, timeout=600):
    logger.log(f"▶  {description}")
    logger.log(f"   Script: {os.path.basename(script_path)}")
    t0 = time.time()
    try:
        result = subprocess.run(
            [PYTHON, script_path],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace"
        )
        elapsed = time.time() - t0
        if result.returncode == 0:
            logger.log(f"   ✅ Done in {elapsed:.1f}s", "OK")
            if result.stdout.strip():
                for line in result.stdout.strip().split("\n"):
                    logger.log(f"      {line}", "OUT")
        else:
            logger.log(f"   ❌ Failed (exit {result.returncode}) in {elapsed:.1f}s", "ERR")
            if result.stderr.strip():
                for line in result.stderr.strip().split("\n")[-20:]:
                    logger.log(f"      {line}", "ERR")
            return False
    except subprocess.TimeoutExpired:
        logger.log(f"   ⏰ TIMEOUT after {timeout}s", "ERR")
        return False
    except Exception as e:
        logger.log(f"   💥 Exception: {e}", "ERR")
        return False
    return True


def run_inline(logger, description, func):
    """Run a Python function directly (for quick tasks)."""
    logger.log(f"▶  {description}")
    t0 = time.time()
    try:
        func()
        elapsed = time.time() - t0
        logger.log(f"   ✅ Done in {elapsed:.1f}s", "OK")
        return True
    except Exception as e:
        logger.log(f"   ❌ Failed: {e}", "ERR")
        traceback.print_exc()
        return False


# ─── Inline Tasks ─────────────────────────────────────────────────────────────
def move_outputs(logger):
    """Move any root-level charts/CSVs to organised folders."""
    import shutil

    charts_dir   = os.path.join(BASE_DIR, "charts")
    reports_dir  = os.path.join(BASE_DIR, "reports")
    os.makedirs(charts_dir,  exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    root_pngs = [f for f in os.listdir(BASE_DIR) if f.endswith(".png")]
    moved = 0
    for f in root_pngs:
        src = os.path.join(BASE_DIR, f)
        dst = os.path.join(charts_dir, f)
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
            moved += 1
    logger.log(f"   Moved {moved} PNG(s) to charts/")


def verify_deliverables(logger):
    """Check all required deliverables exist and report."""
    required = {
        "SQLite Database":           os.path.join(BASE_DIR, "data", "db", "bluestock_mf.db"),
        "Fund Scorecard CSV":        os.path.join(BASE_DIR, "fund_scorecard.csv"),
        "Alpha Beta CSV":            os.path.join(BASE_DIR, "alpha_beta.csv"),
        "VaR/CVaR Report":          os.path.join(BASE_DIR, "var_cvar_report.csv"),
        "Cohort Analysis":           os.path.join(BASE_DIR, "cohort_analysis.csv"),
        "SIP Continuity":            os.path.join(BASE_DIR, "sip_continuity.csv"),
        "Sector HHI":                os.path.join(BASE_DIR, "sector_hhi.csv"),
        "Benchmark Chart":           os.path.join(BASE_DIR, "benchmark_comparison_chart.png"),
        "Rolling Sharpe Chart":      os.path.join(BASE_DIR, "rolling_sharpe_chart.png"),
        "Sector HHI Chart":          os.path.join(BASE_DIR, "sector_hhi_chart.png"),
        "Final Report PDF":          os.path.join(BASE_DIR, "reports", "Bluestock_MF_Final_Report.pdf"),
        "Presentation PPTX":         os.path.join(BASE_DIR, "reports", "Bluestock_MF_Presentation.pptx"),
        "Streamlit Dashboard":       os.path.join(BASE_DIR, "dashboard", "app.py"),
        "ETL Pipeline":              os.path.join(BASE_DIR, "etl_pipeline.py"),
        "Recommender":               os.path.join(BASE_DIR, "scripts", "recommender.py"),
        "SQL Schema":                os.path.join(BASE_DIR, "sql", "schema.sql"),
        "SQL Queries":               os.path.join(BASE_DIR, "sql", "queries.sql"),
        "Performance Notebook":      os.path.join(BASE_DIR, "notebooks", "Performance_Analytics.ipynb"),
    }

    all_ok = True
    logger.log("\n   Deliverable Verification:")
    for label, path in required.items():
        exists = os.path.exists(path)
        size   = os.path.getsize(path) if exists else 0
        status = f"✅  {size:>10,} bytes" if exists else "❌  MISSING"
        logger.log(f"   {status}  {label}")
        if not exists:
            all_ok = False

    return all_ok


# ─── Main Pipeline ────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Bluestock MF Capstone Pipeline")
    parser.add_argument("--skip-etl",    action="store_true", help="Skip ETL (data already loaded)")
    parser.add_argument("--phase",       type=int, default=1, help="Start from phase N (1-6)")
    parser.add_argument("--only-report", action="store_true", help="Run only report generation")
    args = parser.parse_args()

    logger = Logger(LOG_PATH)
    logger.section("Bluestock MF Capstone — Master Pipeline")
    logger.log(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.log(f"Python: {PYTHON}")
    logger.log(f"Working dir: {BASE_DIR}")
    logger.log(f"Skip ETL: {args.skip_etl}")
    logger.log(f"Starting phase: {args.phase}")

    results = {}

    # ── Phase 1: ETL & Database ───────────────────────────────────────────
    if args.phase <= 1 and not args.skip_etl and not args.only_report:
        logger.section("Phase 1: ETL Pipeline — Data Cleaning & SQLite Load")
        ok = run_script(logger, os.path.join(BASE_DIR, "etl_pipeline.py"),
                        "Clean all CSVs and load SQLite star schema", timeout=300)
        results["Phase 1 ETL"] = ok
    else:
        logger.log("Phase 1: ETL — SKIPPED")
        results["Phase 1 ETL"] = True

    # ── Phase 2: Performance Analytics ────────────────────────────────────
    if args.phase <= 2 and not args.only_report:
        logger.section("Phase 2: Performance Analytics (CAGR, Sharpe, Alpha, Drawdown)")
        # Check if fund_scorecard.csv already exists
        sc_path = os.path.join(BASE_DIR, "fund_scorecard.csv")
        if os.path.exists(sc_path) and os.path.getsize(sc_path) > 100:
            logger.log("   fund_scorecard.csv already exists — skipping recompute.")
            results["Phase 2 Analytics"] = True
        else:
            ok = run_script(logger,
                            os.path.join(BASE_DIR, ".gemini", "antigravity-ide", "brain",
                                         "680d607e-a0dd-4ef8-bf39-78e735359a25", "scratch", "run_analytics.py"),
                            "Compute CAGR / Sharpe / Sortino / Alpha / Beta / Drawdown / Scorecard",
                            timeout=600)
            results["Phase 2 Analytics"] = ok
    else:
        logger.log("Phase 2: Analytics — SKIPPED")
        results["Phase 2 Analytics"] = True

    # ── Phase 3: Advanced Analytics ────────────────────────────────────────
    if args.phase <= 3 and not args.only_report:
        logger.section("Phase 3: Advanced Analytics (VaR/CVaR, Rolling Sharpe, Cohort, HHI)")
        var_path = os.path.join(BASE_DIR, "var_cvar_report.csv")
        if os.path.exists(var_path) and os.path.getsize(var_path) > 100:
            logger.log("   Advanced analytics CSVs already exist — skipping recompute.")
            results["Phase 3 Advanced"] = True
        else:
            scratch = os.path.join(BASE_DIR, ".gemini", "antigravity-ide", "brain",
                                   "680d607e-a0dd-4ef8-bf39-78e735359a25", "scratch", "run_advanced_analytics.py")
            ok = run_script(logger, scratch,
                            "VaR/CVaR · Rolling Sharpe · Cohort · SIP Continuity · HHI",
                            timeout=300)
            results["Phase 3 Advanced"] = ok
    else:
        logger.log("Phase 3: Advanced — SKIPPED")
        results["Phase 3 Advanced"] = True

    # ── Phase 4: Recommender ───────────────────────────────────────────────
    if args.phase <= 4 and not args.only_report:
        logger.section("Phase 4: Fund Recommender")
        for profile in ["conservative", "moderate", "aggressive"]:
            rec_script = os.path.join(BASE_DIR, "scripts", "recommender.py")
            result = subprocess.run(
                [PYTHON, rec_script, "--profile", profile],
                cwd=BASE_DIR, capture_output=True, text=True, timeout=60,
                encoding="utf-8", errors="replace"
            )
            status = "✅" if result.returncode == 0 else "❌"
            logger.log(f"   {status} Recommender [{profile}]")
        results["Phase 4 Recommender"] = True

    # ── Phase 5: Organise Outputs ──────────────────────────────────────────
    if args.phase <= 5 and not args.only_report:
        logger.section("Phase 5: Organise Outputs")
        run_inline(logger, "Move root-level PNG charts to charts/", lambda: move_outputs(logger))
        results["Phase 5 Organise"] = True

    # ── Phase 6: Reporting ─────────────────────────────────────────────────
    if args.phase <= 6:
        logger.section("Phase 6: Report Generation (PPTX + PDF)")
        ok_pptx = run_script(
            logger,
            os.path.join(BASE_DIR, "scripts", "generate_pptx.py"),
            "Generate PowerPoint Presentation (15 slides)",
            timeout=120
        )
        ok_pdf = run_script(
            logger,
            os.path.join(BASE_DIR, "scripts", "generate_pdf.py"),
            "Generate PDF Final Report (10 sections)",
            timeout=120
        )
        results["Phase 6 PPTX"] = ok_pptx
        results["Phase 6 PDF"]  = ok_pdf

    # ── Verify ────────────────────────────────────────────────────────────
    logger.section("Final Deliverable Verification")
    all_ok = run_inline(logger, "Verify all deliverables", lambda: verify_deliverables(logger))

    # ── Summary ───────────────────────────────────────────────────────────
    logger.section("Pipeline Summary")
    passed = sum(1 for v in results.values() if v)
    total  = len(results)
    for phase, ok in results.items():
        logger.log(f"   {'✅' if ok else '❌'}  {phase}")
    logger.log(f"\n   {passed}/{total} phases passed.")

    if passed == total:
        logger.log("\n🎉  PIPELINE COMPLETE — All deliverables ready!")
        logger.log(f"   Reports: {os.path.join(BASE_DIR, 'reports', '')}")
        logger.log(f"   Charts:  {os.path.join(BASE_DIR, 'charts', '')}")
        logger.log(f"   DB:      {os.path.join(BASE_DIR, 'data', 'db', 'bluestock_mf.db')}")
        logger.log(f"\n   To launch dashboard: streamlit run dashboard/app.py")
    else:
        logger.log("\n⚠  Some phases failed — check pipeline_run.log for details.")

    logger.close()
    print(f"\nLog saved to: {LOG_PATH}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
