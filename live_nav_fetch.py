from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import re
import sys

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
NAV_DIR = RAW_DIR / "nav_history"
REPORTS = ROOT / "reports"

LIVE_SCHEMES = {
    "125497": "HDFC Top 100 Direct",
    "119551": "SBI Bluechip",
    "120503": "ICICI Bluechip",
    "118632": "Nippon Large Cap",
    "119092": "Axis Bluechip",
    "120841": "Kotak Bluechip",
}


@dataclass
class CodeValidationResult:
    code: str
    in_fund_master: bool
    in_nav_history: bool


def dataframe_to_markdown(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "| |\n|---|"

    columns = list(frame.columns)
    header = "| " + " | ".join(str(column) for column in columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    rows = []
    for _, row in frame.iterrows():
        values = ["" if pd.isna(value) else str(value) for value in row.tolist()]
        rows.append("| " + " | ".join(values) + " |")
    return "\n".join([header, separator, *rows])


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_") or "scheme"


def fetch_nav_payload(scheme_code: str) -> dict[str, Any]:
    response = requests.get(f"https://api.mfapi.in/mf/{scheme_code}", timeout=30)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected response for scheme {scheme_code}")
    return payload


def payload_to_frame(scheme_code: str, scheme_name: str, payload: dict[str, Any]) -> pd.DataFrame:
    nav_rows = payload.get("data", [])
    frame = pd.DataFrame(nav_rows)
    if not frame.empty:
        frame["scheme_code"] = scheme_code
        frame["scheme_name"] = scheme_name
        frame["fetched_at_utc"] = datetime.now(timezone.utc).isoformat()
    return frame


def save_nav_csv(scheme_code: str, scheme_name: str, frame: pd.DataFrame) -> Path:
    NAV_DIR.mkdir(parents=True, exist_ok=True)
    file_name = f"{scheme_code}_{slugify(scheme_name)}.csv"
    output_path = NAV_DIR / file_name
    frame.to_csv(output_path, index=False)
    return output_path


def inspect_fund_master() -> tuple[pd.DataFrame | None, dict[str, list[str]]]:
    candidates = sorted(RAW_DIR.rglob("*fund*master*.csv"))
    if not candidates:
        return None, {}

    fund_master_path = candidates[0]
    frame = pd.read_csv(fund_master_path)
    normalized_columns = {column.lower().strip(): column for column in frame.columns}

    print(f"Fund master source: {fund_master_path}")

    column_map: dict[str, list[str]] = {}
    for label, keywords in {
        "fund houses": ["fund house", "amc", "asset management"],
        "categories": ["category"],
        "sub-categories": ["sub category", "subcategory", "sub-category"],
        "risk grades": ["risk", "risk grade"],
    }.items():
        matching_columns = [
            original
            for normalized, original in normalized_columns.items()
            if any(keyword in normalized for keyword in keywords)
        ]
        if matching_columns:
            column_map[label] = matching_columns
            for matching_column in matching_columns:
                unique_values = frame[matching_column].dropna().astype(str).sort_values().unique().tolist()
                print(f"{label}: {unique_values}")

    return frame, column_map


def summarize_amfi_code_structure(frame: pd.DataFrame, code_column: str) -> None:
    codes = frame[code_column].dropna().astype(str).str.strip()
    unique_codes = codes.drop_duplicates()
    numeric_codes = unique_codes.str.fullmatch(r"\d+")
    code_lengths = unique_codes.str.len().value_counts().sort_index().to_dict()

    print("AMFI scheme code structure:")
    print(f"- unique codes: {len(unique_codes)}")
    print(f"- numeric codes: {int(numeric_codes.sum())} of {len(unique_codes)}")
    print(f"- code lengths: {code_lengths}")
    print("- sample codes:")
    print(unique_codes.head(10).tolist())


def extract_code_column(frame: pd.DataFrame) -> str | None:
    preferred_columns = [
        "amfi code",
        "scheme code",
        "scheme_code",
        "code",
        "fund code",
        "nav code",
    ]
    normalized = {column.lower().strip(): column for column in frame.columns}
    for preferred in preferred_columns:
        if preferred in normalized:
            return normalized[preferred]
    for normalized_name, original in normalized.items():
        if "code" in normalized_name:
            return original
    return None


def load_nav_history_codes() -> set[str]:
    nav_codes: set[str] = set()
    if not NAV_DIR.exists():
        return nav_codes

    for csv_path in NAV_DIR.glob("*.csv"):
        try:
            frame = pd.read_csv(csv_path)
        except Exception:
            continue
        if "scheme_code" in frame.columns:
            nav_codes.update(frame["scheme_code"].dropna().astype(str).tolist())
        else:
            code_from_name = csv_path.stem.split("_")[0]
            nav_codes.add(code_from_name)
    return nav_codes


def validate_amfi_codes() -> list[CodeValidationResult]:
    fund_master_frame, _ = inspect_fund_master()
    nav_history_codes = load_nav_history_codes()
    results: list[CodeValidationResult] = []

    if fund_master_frame is None:
        print("No fund master CSV found under data/raw.")
        return results

    code_column = extract_code_column(fund_master_frame)
    if code_column is None:
        print("Could not find a scheme code column in fund master.")
        return results

    summarize_amfi_code_structure(fund_master_frame, code_column)

    fund_master_codes = (
        fund_master_frame[code_column].dropna().astype(str).str.strip().tolist()
    )
    unique_fund_master_codes = sorted(set(fund_master_codes))

    for code in unique_fund_master_codes:
        results.append(
            CodeValidationResult(
                code=code,
                in_fund_master=True,
                in_nav_history=code in nav_history_codes,
            )
        )

    missing_codes = [result.code for result in results if not result.in_nav_history]
    print(f"AMFI codes checked: {len(results)}")
    print(f"Codes missing from NAV history: {missing_codes if missing_codes else 'none'}")

    REPORTS.mkdir(parents=True, exist_ok=True)
    validation_frame = pd.DataFrame([result.__dict__ for result in results])
    validation_frame.to_csv(REPORTS / "amfi_code_validation.csv", index=False)
    (REPORTS / "amfi_code_validation.md").write_text(
        dataframe_to_markdown(validation_frame),
        encoding="utf-8",
    )
    return results


def main() -> int:
    fetched_files: list[Path] = []

    for scheme_code, scheme_name in LIVE_SCHEMES.items():
        payload = fetch_nav_payload(scheme_code)
        frame = payload_to_frame(scheme_code, scheme_name, payload)
        output_path = save_nav_csv(scheme_code, scheme_name, frame)
        fetched_files.append(output_path)
        print(f"Saved {scheme_code} -> {output_path}")

    validate_amfi_codes()

    print("\nData quality summary:")
    print(f"Fetched {len(fetched_files)} scheme histories")
    print(f"Saved files: {[path.name for path in fetched_files]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
