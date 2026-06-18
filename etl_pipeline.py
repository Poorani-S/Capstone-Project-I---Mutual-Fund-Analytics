from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import sqlite3

import pandas as pd
from sqlalchemy import create_engine


ROOT = Path(__file__).resolve().parent
PROCESSED_DIR = ROOT / "data" / "processed"
DB_DIR = ROOT / "data" / "db"
DB_PATH = DB_DIR / "bluestock_mf.db"
REPORTS_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"
SCHEMA_PATH = SQL_DIR / "schema.sql"
QUERIES_PATH = SQL_DIR / "queries.sql"

SOURCE_FILES = {
    "fund_master": "01_fund_master.csv",
    "nav_history": "02_nav_history.csv",
    "aum_by_fund_house": "03_aum_by_fund_house.csv",
    "monthly_sip_inflows": "04_monthly_sip_inflows.csv",
    "category_inflows": "05_category_inflows.csv",
    "industry_folio_count": "06_industry_folio_count.csv",
    "scheme_performance": "07_scheme_performance.csv",
    "investor_transactions": "08_investor_transactions.csv",
    "portfolio_holdings": "09_portfolio_holdings.csv",
    "benchmark_indices": "10_benchmark_indices.csv",
}

TRANSACTION_TYPE_MAP = {
    "sip": "SIP",
    "systematic investment plan": "SIP",
    "lumpsum": "Lumpsum",
    "lump sum": "Lumpsum",
    "redemption": "Redemption",
}
KYC_VALUES = {"Verified", "Pending"}

NUMERIC_PERFORMANCE_COLUMNS = [
    "return_1yr_pct",
    "return_3yr_pct",
    "return_5yr_pct",
    "benchmark_3yr_pct",
    "alpha",
    "beta",
    "sharpe_ratio",
    "sortino_ratio",
    "std_dev_ann_pct",
    "max_drawdown_pct",
    "aum_crore",
    "expense_ratio_pct",
]


@dataclass
class CleaningSummary:
    dataset: str
    source_rows: int
    cleaned_rows: int
    notes: str


def resolve_source_path(file_name: str) -> Path:
    candidates = [
        ROOT / "datasets" / file_name,
        ROOT / file_name,
        ROOT / "data" / "raw" / file_name
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Could not locate source file: {file_name}")


def standardize_text_series(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip()


def load_sources() -> dict[str, pd.DataFrame]:
    parse_map = {
        "nav_history": ["date"],
        "aum_by_fund_house": ["date"],
        "monthly_sip_inflows": ["month"],
        "category_inflows": ["month"],
        "industry_folio_count": ["month"],
        "investor_transactions": ["transaction_date"],
        "portfolio_holdings": ["portfolio_date"],
        "benchmark_indices": ["date"],
    }

    frames: dict[str, pd.DataFrame] = {}
    for dataset, file_name in SOURCE_FILES.items():
        path = resolve_source_path(file_name)
        parse_dates = parse_map.get(dataset, None)
        if dataset in {"monthly_sip_inflows", "category_inflows", "industry_folio_count"}:
            frame = pd.read_csv(path)
            frame[parse_dates[0]] = pd.to_datetime(frame[parse_dates[0]], format="%Y-%m")
        else:
            frame = pd.read_csv(path, parse_dates=parse_dates)
        frames[dataset] = frame
    return frames


def clean_fund_master(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    notes: list[str] = []

    for column in cleaned.columns:
        if cleaned[column].dtype == "object":
            cleaned[column] = standardize_text_series(cleaned[column])

    cleaned["amfi_code"] = cleaned["amfi_code"].astype(str)
    cleaned["launch_date"] = pd.to_datetime(cleaned["launch_date"], errors="coerce")

    numeric_columns = [
        "expense_ratio_pct",
        "exit_load_pct",
        "min_sip_amount",
        "min_lumpsum_amount",
    ]
    for column in numeric_columns:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    before = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["amfi_code"], keep="first")
    if len(cleaned) != before:
        notes.append(f"dropped {before - len(cleaned)} duplicate fund rows")

    cleaned = cleaned.sort_values(["amfi_code", "scheme_name"]).reset_index(drop=True)
    return cleaned, notes or ["no anomalies"]


def clean_nav_history(frame: pd.DataFrame, fund_master: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    notes: list[str] = []

    cleaned["amfi_code"] = cleaned["amfi_code"].astype(str).str.strip()
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    cleaned["nav"] = pd.to_numeric(cleaned["nav"], errors="coerce")
    cleaned = cleaned.dropna(subset=["amfi_code", "date", "nav"])
    cleaned = cleaned.loc[cleaned["nav"] > 0].copy()

    before = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["amfi_code", "date"], keep="last")
    if len(cleaned) != before:
        notes.append(f"dropped {before - len(cleaned)} duplicate NAV rows")

    cleaned = cleaned.sort_values(["amfi_code", "date"])
    scheme_lookup = fund_master.set_index("amfi_code")["scheme_name"].to_dict()

    reindexed_frames: list[pd.DataFrame] = []
    for amfi_code, group in cleaned.groupby("amfi_code", sort=True):
        group = group.sort_values("date").set_index("date")
        original_dates = set(group.index)
        full_range = pd.date_range(group.index.min(), group.index.max(), freq="D")
        group = group.reindex(full_range)
        group["nav"] = group["nav"].ffill().bfill()
        group["amfi_code"] = amfi_code
        group["scheme_name"] = scheme_lookup.get(amfi_code, "")
        group["is_forward_filled"] = (~group.index.isin(original_dates)).astype(int)
        group = group.reset_index(names="date")
        reindexed_frames.append(group)

    cleaned = pd.concat(reindexed_frames, ignore_index=True)
    cleaned = cleaned.loc[cleaned["nav"] > 0].copy()
    cleaned = cleaned[["amfi_code", "scheme_name", "date", "nav", "is_forward_filled"]]
    cleaned = cleaned.sort_values(["amfi_code", "date"]).reset_index(drop=True)
    notes.append("forward-filled weekends and holidays onto a daily calendar")
    notes.append("validated NAV values are greater than zero")
    return cleaned, notes


def clean_aum_by_fund_house(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    cleaned["fund_house"] = standardize_text_series(cleaned["fund_house"])
    for column in ["aum_lakh_crore", "aum_crore", "num_schemes"]:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
    cleaned = cleaned.dropna(subset=["date", "fund_house"])
    cleaned = cleaned.drop_duplicates(subset=["date", "fund_house"], keep="last")
    cleaned = cleaned.sort_values(["fund_house", "date"]).reset_index(drop=True)
    return cleaned, ["normalized dates and numeric fields"]


def reindex_monthly_series(frame: pd.DataFrame, date_column: str, group_columns: list[str]) -> pd.DataFrame:
    working = frame.copy()
    working[date_column] = pd.to_datetime(working[date_column], errors="coerce")
    working = working.dropna(subset=[date_column])
    working[date_column] = working[date_column].dt.to_period("M").dt.to_timestamp()

    if not group_columns:
        working = working.sort_values(date_column).set_index(date_column)
        monthly_range = pd.date_range(working.index.min(), working.index.max(), freq="MS")
        return working.reindex(monthly_range).ffill().reset_index(names=date_column)

    expanded_frames: list[pd.DataFrame] = []
    for group_values, group in working.groupby(group_columns, dropna=False):
        group = group.sort_values(date_column).set_index(date_column)
        monthly_range = pd.date_range(group.index.min(), group.index.max(), freq="MS")
        group = group.reindex(monthly_range).ffill()
        if not isinstance(group_values, tuple):
            group_values = (group_values,)
        for column, value in zip(group_columns, group_values):
            group[column] = value
        group = group.reset_index(names=date_column)
        expanded_frames.append(group)

    return pd.concat(expanded_frames, ignore_index=True)


def clean_monthly_sip_inflows(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    cleaned = reindex_monthly_series(cleaned, "month", [])
    cleaned["month"] = pd.to_datetime(cleaned["month"], errors="coerce")
    for column in ["sip_inflow_crore", "active_sip_accounts_crore", "new_sip_accounts_lakh", "sip_aum_lakh_crore", "yoy_growth_pct"]:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
    cleaned = cleaned.sort_values("month").reset_index(drop=True)
    return cleaned, ["monthly series aligned to a full month-start range"]


def clean_category_inflows(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    cleaned = reindex_monthly_series(cleaned, "month", ["category"])
    cleaned["month"] = pd.to_datetime(cleaned["month"], errors="coerce")
    cleaned["category"] = standardize_text_series(cleaned["category"])
    cleaned["net_inflow_crore"] = pd.to_numeric(cleaned["net_inflow_crore"], errors="coerce")
    cleaned = cleaned.sort_values(["category", "month"]).reset_index(drop=True)
    return cleaned, ["monthly category inflows aligned to a full month-start range"]


def clean_industry_folio_count(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    cleaned = reindex_monthly_series(cleaned, "month", [])
    cleaned["month"] = pd.to_datetime(cleaned["month"], errors="coerce")
    for column in ["total_folios_crore", "equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
    cleaned = cleaned.sort_values("month").reset_index(drop=True)
    return cleaned, ["monthly folio series aligned to a full month-start range"]


def clean_scheme_performance(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    notes: list[str] = []
    cleaned["amfi_code"] = cleaned["amfi_code"].astype(str).str.strip()
    cleaned["scheme_name"] = standardize_text_series(cleaned["scheme_name"])
    cleaned["fund_house"] = standardize_text_series(cleaned["fund_house"])
    cleaned["category"] = standardize_text_series(cleaned["category"])
    cleaned["plan"] = standardize_text_series(cleaned["plan"])
    cleaned["risk_grade"] = standardize_text_series(cleaned["risk_grade"])

    for column in NUMERIC_PERFORMANCE_COLUMNS + ["morningstar_rating"]:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    cleaned["anomaly_flag"] = "ok"
    cleaned["anomaly_notes"] = ""

    expense_mask = cleaned["expense_ratio_pct"].between(0.1, 2.5, inclusive="both")
    cleaned.loc[~expense_mask, "anomaly_flag"] = "review"
    cleaned.loc[~expense_mask, "anomaly_notes"] = "expense_ratio_out_of_range"
    if not expense_mask.all():
        notes.append(f"flagged {(~expense_mask).sum()} expense ratio anomaly rows")

    numeric_mask = cleaned[NUMERIC_PERFORMANCE_COLUMNS].apply(pd.to_numeric, errors="coerce").notna().all(axis=1)
    cleaned.loc[~numeric_mask, "anomaly_flag"] = "review"
    cleaned.loc[~numeric_mask, "anomaly_notes"] = cleaned.loc[~numeric_mask, "anomaly_notes"].replace("", "non_numeric_return_value")
    if not numeric_mask.all():
        notes.append(f"flagged {(~numeric_mask).sum()} numeric anomaly rows")

    cleaned = cleaned.drop_duplicates(subset=["amfi_code"], keep="first")
    cleaned = cleaned.sort_values(["fund_house", "category", "scheme_name"]).reset_index(drop=True)
    return cleaned, notes or ["validated numeric columns and expense ratio range"]


def clean_investor_transactions(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    notes: list[str] = []
    cleaned["transaction_row_id"] = range(1, len(cleaned) + 1)
    cleaned["transaction_date"] = pd.to_datetime(cleaned["transaction_date"], errors="coerce")
    cleaned["amfi_code"] = cleaned["amfi_code"].astype(str).str.strip()
    cleaned["transaction_type"] = (
        cleaned["transaction_type"].astype(str).str.strip().str.lower().map(TRANSACTION_TYPE_MAP)
    )
    cleaned["amount_inr"] = pd.to_numeric(cleaned["amount_inr"], errors="coerce")
    cleaned["kyc_status"] = standardize_text_series(cleaned["kyc_status"])

    before = len(cleaned)
    cleaned = cleaned.dropna(subset=["transaction_date", "amfi_code", "transaction_type", "amount_inr"])
    cleaned = cleaned.loc[cleaned["amount_inr"] > 0].copy()
    cleaned = cleaned.loc[cleaned["kyc_status"].isin(KYC_VALUES)].copy()
    after = len(cleaned)
    if after != before:
        notes.append(f"removed {before - after} invalid transaction rows")

    cleaned["state"] = standardize_text_series(cleaned["state"])
    cleaned["city"] = standardize_text_series(cleaned["city"])
    cleaned["city_tier"] = standardize_text_series(cleaned["city_tier"]).str.upper()
    cleaned["age_group"] = standardize_text_series(cleaned["age_group"])
    cleaned["gender"] = standardize_text_series(cleaned["gender"])
    cleaned["payment_mode"] = standardize_text_series(cleaned["payment_mode"])
    cleaned["annual_income_lakh"] = pd.to_numeric(cleaned["annual_income_lakh"], errors="coerce")

    cleaned = cleaned.drop_duplicates(subset=["transaction_row_id"], keep="first")
    cleaned = cleaned.sort_values(["transaction_date", "transaction_row_id"]).reset_index(drop=True)
    return cleaned, notes or ["standardized transaction types and validated positive amounts"]


def clean_portfolio_holdings(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    cleaned["portfolio_date"] = pd.to_datetime(cleaned["portfolio_date"], errors="coerce")
    cleaned["amfi_code"] = cleaned["amfi_code"].astype(str).str.strip()
    cleaned["stock_symbol"] = standardize_text_series(cleaned["stock_symbol"])
    cleaned["stock_name"] = standardize_text_series(cleaned["stock_name"])
    cleaned["sector"] = standardize_text_series(cleaned["sector"])
    cleaned["weight_pct"] = pd.to_numeric(cleaned["weight_pct"], errors="coerce")
    cleaned["market_value_cr"] = pd.to_numeric(cleaned["market_value_cr"], errors="coerce")
    cleaned["current_price_inr"] = pd.to_numeric(cleaned["current_price_inr"], errors="coerce")
    cleaned = cleaned.dropna(subset=["portfolio_date", "amfi_code"])
    cleaned = cleaned.drop_duplicates(subset=["amfi_code", "stock_symbol", "portfolio_date"], keep="last")
    cleaned = cleaned.sort_values(["amfi_code", "portfolio_date", "stock_symbol"]).reset_index(drop=True)
    return cleaned, ["normalized portfolio holdings fields"]


def clean_benchmark_indices(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cleaned = frame.copy()
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    cleaned["index_name"] = standardize_text_series(cleaned["index_name"])
    cleaned["close_value"] = pd.to_numeric(cleaned["close_value"], errors="coerce")
    cleaned = cleaned.dropna(subset=["date", "index_name", "close_value"])
    cleaned = cleaned.drop_duplicates(subset=["date", "index_name"], keep="last")
    cleaned = cleaned.sort_values(["index_name", "date"]).reset_index(drop=True)
    return cleaned, ["normalized benchmark index fields"]


def build_dim_date(nav_history: pd.DataFrame) -> pd.DataFrame:
    min_date = nav_history["date"].min().normalize()
    max_date = nav_history["date"].max().normalize()
    date_range = pd.date_range(min_date, max_date, freq="D")
    dim_date = pd.DataFrame({"date_key": date_range.strftime("%Y-%m-%d")})
    dim_date["calendar_date"] = date_range
    dim_date["year"] = date_range.year
    dim_date["quarter"] = date_range.quarter
    dim_date["month"] = date_range.month
    dim_date["month_name"] = date_range.strftime("%B")
    dim_date["day"] = date_range.day
    dim_date["day_name"] = date_range.strftime("%A")
    dim_date["day_of_week"] = date_range.dayofweek
    dim_date["is_weekend"] = (dim_date["day_of_week"] >= 5).astype(int)
    return dim_date


def build_dim_fund(fund_master: pd.DataFrame) -> pd.DataFrame:
    dim_fund = fund_master.copy()
    dim_fund["date_key"] = dim_fund["launch_date"].dt.strftime("%Y-%m-%d")
    return dim_fund


def build_fact_nav(nav_history: pd.DataFrame) -> pd.DataFrame:
    fact_nav = nav_history.copy()
    fact_nav["date_key"] = fact_nav["date"].dt.strftime("%Y-%m-%d")
    return fact_nav[["amfi_code", "date_key", "date", "nav", "scheme_name", "is_forward_filled"]]


def build_fact_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    fact_tx = transactions.copy()
    fact_tx["date_key"] = fact_tx["transaction_date"].dt.strftime("%Y-%m-%d")
    return fact_tx[[
        "transaction_row_id",
        "date_key",
        "transaction_date",
        "amfi_code",
        "transaction_type",
        "amount_inr",
        "state",
        "city",
        "city_tier",
        "age_group",
        "gender",
        "annual_income_lakh",
        "payment_mode",
        "kyc_status",
    ]]


def build_fact_performance(performance: pd.DataFrame) -> pd.DataFrame:
    return performance.copy()


def build_fact_aum(aum: pd.DataFrame) -> pd.DataFrame:
    fact_aum = aum.copy()
    fact_aum["date_key"] = fact_aum["date"].dt.strftime("%Y-%m-%d")
    return fact_aum[["date_key", "date", "fund_house", "aum_lakh_crore", "aum_crore", "num_schemes"]]


def execute_schema() -> None:
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Missing schema file: {SCHEMA_PATH}")
    DB_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.commit()


def write_clean_csvs(cleaned_frames: dict[str, pd.DataFrame]) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for dataset, frame in cleaned_frames.items():
        output_path = PROCESSED_DIR / SOURCE_FILES[dataset]
        frame.to_csv(output_path, index=False)


def load_table(engine, table_name: str, frame: pd.DataFrame) -> None:
    frame.to_sql(table_name, engine, if_exists="replace", index=False)


def verify_row_counts(engine, cleaned_frames: dict[str, pd.DataFrame]) -> list[str]:
    mismatches: list[str] = []
    with engine.connect() as connection:
        for dataset, frame in cleaned_frames.items():
            table_name = dataset
            row_count = connection.exec_driver_sql(f"SELECT COUNT(*) FROM {table_name}").scalar_one()
            if row_count != len(frame):
                mismatches.append(f"{table_name}: source={len(frame)} db={row_count}")
    return mismatches


def write_quality_summary(summaries: list[CleaningSummary]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# Day 2 Data Quality Summary", ""]
    for summary in summaries:
        lines.append(f"- {summary.dataset}: {summary.source_rows} -> {summary.cleaned_rows} rows; {summary.notes}")
    (REPORTS_DIR / "day2_data_quality_summary.md").write_text("\n".join(lines), encoding="utf-8")


def write_data_dictionary() -> None:
    source_descriptions = [
        ("fund_master", "Scheme master with AMFI codes, fund house, category, risk, launch date, and fees."),
        ("nav_history", "Daily NAV history expanded to a full calendar date range and forward-filled across weekends and holidays."),
        ("aum_by_fund_house", "Quarterly AUM snapshots by fund house with AUM units in lakh crore and crore."),
        ("monthly_sip_inflows", "Monthly SIP inflow trend with active accounts, new accounts, SIP AUM, and YoY growth."),
        ("category_inflows", "Monthly category-level net inflows across equity, debt, hybrid, and thematic buckets."),
        ("industry_folio_count", "Monthly folio counts across total, equity, debt, hybrid, and other folios."),
        ("scheme_performance", "Scheme-level performance metrics including returns, beta, Sharpe ratio, drawdown, and expense ratio."),
        ("investor_transactions", "Investor transaction records with transaction type, amount, geography, age, gender, income, and KYC status."),
        ("portfolio_holdings", "Latest portfolio holdings with sector weights and market values by scheme."),
        ("benchmark_indices", "Daily benchmark index close values used for comparative analysis."),
    ]

    lines = ["# Data Dictionary", ""]
    lines.append("## Source Datasets")
    lines.append("")
    for name, description in source_descriptions:
        lines.append(f"- {name}: {description}")
    lines.append("")
    lines.append("## Star Schema Tables")
    lines.append("")
    lines.append("- dim_fund: one row per scheme, keyed by amfi_code.")
    lines.append("- dim_date: one row per calendar date, keyed by date_key.")
    lines.append("- fact_nav: daily NAV observations keyed by (amfi_code, date_key).")
    lines.append("- fact_transactions: investor transactions keyed by transaction_row_id.")
    lines.append("- fact_performance: one row per scheme with return and risk metrics keyed by amfi_code.")
    lines.append("- fact_aum: AUM snapshots keyed by (date_key, fund_house).")
    (ROOT / "data_dictionary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    frames = load_sources()

    cleaners: dict[str, Callable[..., tuple[pd.DataFrame, list[str]]]] = {
        "fund_master": clean_fund_master,
        "nav_history": clean_nav_history,
        "aum_by_fund_house": clean_aum_by_fund_house,
        "monthly_sip_inflows": clean_monthly_sip_inflows,
        "category_inflows": clean_category_inflows,
        "industry_folio_count": clean_industry_folio_count,
        "scheme_performance": clean_scheme_performance,
        "investor_transactions": clean_investor_transactions,
        "portfolio_holdings": clean_portfolio_holdings,
        "benchmark_indices": clean_benchmark_indices,
    }

    cleaned_frames: dict[str, pd.DataFrame] = {}
    summaries: list[CleaningSummary] = []

    fund_master_clean, fund_master_notes = clean_fund_master(frames["fund_master"])
    cleaned_frames["fund_master"] = fund_master_clean
    summaries.append(CleaningSummary("fund_master", len(frames["fund_master"]), len(fund_master_clean), "; ".join(fund_master_notes)))

    nav_history_clean, nav_notes = clean_nav_history(frames["nav_history"], fund_master_clean)
    cleaned_frames["nav_history"] = nav_history_clean
    summaries.append(CleaningSummary("nav_history", len(frames["nav_history"]), len(nav_history_clean), "; ".join(nav_notes)))

    for dataset in [
        "aum_by_fund_house",
        "monthly_sip_inflows",
        "category_inflows",
        "industry_folio_count",
        "scheme_performance",
        "investor_transactions",
        "portfolio_holdings",
        "benchmark_indices",
    ]:
        if dataset == "aum_by_fund_house":
            cleaned, notes = clean_aum_by_fund_house(frames[dataset])
        elif dataset == "monthly_sip_inflows":
            cleaned, notes = clean_monthly_sip_inflows(frames[dataset])
        elif dataset == "category_inflows":
            cleaned, notes = clean_category_inflows(frames[dataset])
        elif dataset == "industry_folio_count":
            cleaned, notes = clean_industry_folio_count(frames[dataset])
        elif dataset == "scheme_performance":
            cleaned, notes = clean_scheme_performance(frames[dataset])
        elif dataset == "investor_transactions":
            cleaned, notes = clean_investor_transactions(frames[dataset])
        elif dataset == "portfolio_holdings":
            cleaned, notes = clean_portfolio_holdings(frames[dataset])
        else:
            cleaned, notes = clean_benchmark_indices(frames[dataset])
        cleaned_frames[dataset] = cleaned
        summaries.append(CleaningSummary(dataset, len(frames[dataset]), len(cleaned), "; ".join(notes)))

    write_clean_csvs(cleaned_frames)
    write_quality_summary(summaries)
    write_data_dictionary()
    execute_schema()

    engine = create_engine(f"sqlite:///{DB_PATH}")

    for dataset, frame in cleaned_frames.items():
        load_table(engine, dataset, frame)

    dim_fund = build_dim_fund(fund_master_clean)
    dim_date = build_dim_date(nav_history_clean)
    fact_nav = build_fact_nav(nav_history_clean)
    fact_transactions = build_fact_transactions(cleaned_frames["investor_transactions"])
    fact_performance = build_fact_performance(cleaned_frames["scheme_performance"])
    fact_aum = build_fact_aum(cleaned_frames["aum_by_fund_house"])

    load_table(engine, "dim_fund", dim_fund)
    load_table(engine, "dim_date", dim_date)
    load_table(engine, "fact_nav", fact_nav)
    load_table(engine, "fact_transactions", fact_transactions)
    load_table(engine, "fact_performance", fact_performance)
    load_table(engine, "fact_aum", fact_aum)

    mismatches = verify_row_counts(engine, cleaned_frames)
    if mismatches:
        print("Row count mismatches detected:")
        for mismatch in mismatches:
            print(mismatch)
        return 1

    print("Cleaned datasets written to data/processed/")
    print(f"SQLite database written to {DB_PATH}")
    print("Row counts verified for all cleaned source tables")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
