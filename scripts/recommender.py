"""
Bluestock MF Capstone — Risk-Based Fund Recommender
Day 6 Deliverable: Recommender engine based on investor risk profile.
"""
import pandas as pd
import os

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORECARD = os.path.join(BASE_DIR, "fund_scorecard.csv")
VAR_CVAR  = os.path.join(BASE_DIR, "var_cvar_report.csv")
HHI       = os.path.join(BASE_DIR, "sector_hhi.csv")

# ─── Utility ─────────────────────────────────────────────────────────────────

def load_scorecard() -> pd.DataFrame:
    """Load and enrich fund scorecard with risk metrics."""
    sc = pd.read_csv(SCORECARD)
    sc["amfi_code"] = sc["amfi_code"].astype(str)

    if os.path.exists(VAR_CVAR):
        vc = pd.read_csv(VAR_CVAR)[["amfi_code", "var_95_pct", "cvar_95_pct"]]
        vc["amfi_code"] = vc["amfi_code"].astype(str)
        sc = sc.merge(vc, on="amfi_code", how="left")

    if os.path.exists(HHI):
        hh = pd.read_csv(HHI)[["amfi_code", "sector_hhi"]]
        hh["amfi_code"] = hh["amfi_code"].astype(str)
        sc = sc.merge(hh, on="amfi_code", how="left")

    return sc


def recommend(
    risk_profile: str = "moderate",
    top_n: int = 5,
    min_cagr_3yr: float = None,
    max_expense_ratio: float = None,
) -> pd.DataFrame:
    """
    Return top N fund recommendations given investor risk profile.

    Parameters
    ----------
    risk_profile : str
        'conservative' | 'moderate' | 'aggressive'
    top_n : int
        Number of funds to return.
    min_cagr_3yr : float, optional
        Minimum 3-year CAGR threshold (e.g., 0.10 = 10%).
    max_expense_ratio : float, optional
        Maximum expense ratio allowed (e.g., 1.5).

    Returns
    -------
    pd.DataFrame with recommended funds and key metrics.
    """
    sc = load_scorecard()
    profile = risk_profile.strip().lower()

    # Profile-based filters
    DD_COL = "max_drawdown_pct"
    SHARPE_COL = "sharpe_ratio"
    CAGR_COL = "cagr_3yr_pct"
    ER_COL = "expense_ratio_pct"

    if profile == "conservative":
        mask = sc[DD_COL] >= -15.0      # max 15% drawdown
        if "cvar_95_pct" in sc.columns:
            mask &= sc["cvar_95_pct"] >= -2.5   # max 2.5% daily CVaR
    elif profile == "aggressive":
        mask = sc[SHARPE_COL] >= sc[SHARPE_COL].quantile(0.4)
    else:  # moderate
        mask = sc[DD_COL] >= -25.0

    # Optional overrides
    if min_cagr_3yr is not None and CAGR_COL in sc.columns:
        mask &= sc[CAGR_COL] >= (min_cagr_3yr * 100) # Assuming min_cagr_3yr comes as 0.10 for 10%
    if max_expense_ratio is not None and ER_COL in sc.columns:
        mask &= sc[ER_COL] <= max_expense_ratio

    filtered = sc[mask].copy()
    if filtered.empty:
        print(f"⚠  No funds match the '{profile}' profile with given constraints. Relaxing filters...")
        filtered = sc.copy()

    # Sort by composite score
    SCORE_COL = "scorecard_score"
    score_col = SCORE_COL if SCORE_COL in filtered.columns else filtered.columns[-1]
    result    = filtered.nlargest(top_n, score_col)

    output_cols = [c for c in [
        "scheme_name", SCORE_COL, CAGR_COL, SHARPE_COL,
        "sortino_ratio", DD_COL, ER_COL, "var_95_pct", "cvar_95_pct"
    ] if c in result.columns]

    return result[output_cols].reset_index(drop=True)


# ─── CLI ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Bluestock MF Fund Recommender")
    parser.add_argument("--profile", default="moderate",
                        choices=["conservative", "moderate", "aggressive"],
                        help="Investor risk profile")
    parser.add_argument("--top_n", type=int, default=5, help="Number of recommendations")
    parser.add_argument("--min_cagr", type=float, default=None, help="Minimum 3yr CAGR (e.g., 0.10)")
    parser.add_argument("--max_expense", type=float, default=None, help="Max expense ratio (e.g., 1.5)")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f" Bluestock MF Recommender — Risk Profile: {args.profile.upper()}")
    print(f"{'='*60}\n")

    recs = recommend(
        risk_profile=args.profile,
        top_n=args.top_n,
        min_cagr_3yr=args.min_cagr,
        max_expense_ratio=args.max_expense
    )

    pd.set_option("display.max_colwidth", 45)
    pd.set_option("display.float_format", "{:.4f}".format)
    print(recs.to_string(index=False))
    print(f"\n✅ {len(recs)} funds recommended for '{args.profile}' profile.")

    # Save to CSV
    out_path = os.path.join(BASE_DIR, f"recommendations_{args.profile}.csv")
    recs.to_csv(out_path, index=False)
    print(f"💾 Saved: {out_path}")
