"""
transform.py — Clean and normalize raw CSVs into analytics-ready files in `data/clean/`.

Operations:
* drop fully-null financial rows
* normalize fiscal year column
* strip/Title-case company names
* derive simple KPIs when missing (growth % vs prior year)
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"


def _latest_raw_csv() -> Path | None:
    if not RAW_DIR.exists():
        return None
    files = sorted(RAW_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def clean_company_name(name: str) -> str:
    name = re.sub(r"\s+", " ", str(name)).strip()
    return name.title() if name else name


def standardize_year(series: pd.Series) -> pd.Series:
    """Accept `FY2023`, `2023-24`, or plain `2023` → ending calendar year as int."""
    out = []
    for v in series.astype(str):
        m = re.search(r"(20\d{2})", v)
        out.append(int(m.group(1)) if m else pd.NA)
    return pd.Series(out, dtype="Int64")


def main():
    parser = argparse.ArgumentParser(description="ETL transform stage")
    parser.add_argument("--input", type=str, default="", help="Explicit raw CSV path")
    args = parser.parse_args()

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    src = Path(args.input) if args.input else _latest_raw_csv()
    if not src or not src.exists():
        raise SystemExit("No raw CSV found. Run `python etl/extract.py` first.")

    df = pd.read_csv(src)
    df.columns = [c.strip().lower() for c in df.columns]

    if "company_name" in df.columns:
        df["company_name"] = df["company_name"].map(clean_company_name)

    year_col = "fy" if "fy" in df.columns else ("year" if "year" in df.columns else None)
    if year_col:
        df["year"] = standardize_year(df[year_col])
    elif "year" not in df.columns:
        df["year"] = pd.NA

    df = df.dropna(how="all")
    numeric_cols = [c for c in df.columns if c.endswith("_cr") or c in ("eps", "roe", "roce")]
    for c in numeric_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Example derived metrics when columns exist
    if {"revenue_cr", "company_symbol", "year"}.issubset(df.columns):
        df = df.sort_values(["company_symbol", "year"])
        df["sales_growth_pct"] = (
            df.groupby("company_symbol")["revenue_cr"].pct_change() * 100.0
        )
    if {"net_profit_cr", "company_symbol", "year"}.issubset(df.columns):
        df = df.sort_values(["company_symbol", "year"])
        df["profit_growth_pct"] = (
            df.groupby("company_symbol")["net_profit_cr"].pct_change() * 100.0
        )

    out = CLEAN_DIR / f"clean_{src.stem}.csv"
    df.to_csv(out, index=False)
    print(f"Wrote cleaned dataset: {out}")


if __name__ == "__main__":
    main()
