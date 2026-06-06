from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA_RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports"


@dataclass
class DatasetAudit:
    file_name: str
    rows: int
    columns: int
    missing_cells: int
    duplicate_rows: int
    notes: str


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


def discover_csv_files(base_path: Path) -> list[Path]:
    if not base_path.exists():
        return []
    return sorted(path for path in base_path.rglob("*.csv") if path.is_file())


def print_dataframe_preview(file_path: Path, frame: pd.DataFrame) -> None:
    print(f"\n=== {file_path.name} ===")
    print(f"shape: {frame.shape}")
    print("dtypes:")
    print(frame.dtypes)
    print("head:")
    print(frame.head().to_string(index=False))


def summarize_dataframe(file_path: Path) -> DatasetAudit:
    frame = pd.read_csv(file_path)
    print_dataframe_preview(file_path, frame)

    missing_cells = int(frame.isna().sum().sum())
    duplicate_rows = int(frame.duplicated().sum())

    notes: list[str] = []
    if missing_cells:
        notes.append(f"missing_cells={missing_cells}")
    if duplicate_rows:
        notes.append(f"duplicate_rows={duplicate_rows}")
    if frame.empty:
        notes.append("empty_file")
    if not notes:
        notes.append("no obvious anomalies")

    print("anomalies:")
    print(", ".join(notes))

    return DatasetAudit(
        file_name=file_path.name,
        rows=int(frame.shape[0]),
        columns=int(frame.shape[1]),
        missing_cells=missing_cells,
        duplicate_rows=duplicate_rows,
        notes="; ".join(notes),
    )


def write_audit_reports(audits: list[DatasetAudit]) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    audit_frame = pd.DataFrame([audit.__dict__ for audit in audits])
    audit_csv = REPORTS / "raw_dataset_audit.csv"
    audit_md = REPORTS / "raw_dataset_audit.md"
    audit_frame.to_csv(audit_csv, index=False)
    audit_md.write_text(dataframe_to_markdown(audit_frame), encoding="utf-8")


def main() -> int:
    csv_files = discover_csv_files(DATA_RAW)
    if not csv_files:
        print(f"No CSV files found under {DATA_RAW}")
        return 1

    print(f"Found {len(csv_files)} CSV file(s) under {DATA_RAW}")
    audits = [summarize_dataframe(csv_file) for csv_file in csv_files]
    write_audit_reports(audits)
    print(f"\nAudit written to {REPORTS / 'raw_dataset_audit.csv'}")
    if len(csv_files) != 10:
        print(f"Note: expected 10 datasets, but found {len(csv_files)} CSV file(s) in the current workspace.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
