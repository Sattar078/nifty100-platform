"""
extract.py — Pull raw financial inputs into `data/raw/` as CSV.

Supports:
* `--source path/to/file.csv` — copy/read an external CSV into `data/raw/`
* default — materialize a small bundled sample extract for local demos
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"


def default_sample_frame() -> pd.DataFrame:
    """Wide-row sample compatible with `transform.py` / `load.py` column names."""
    rows = []
    for i in range(1, 6):
        rows.append(
            {
                "company_symbol": f"NF{i:03d}",
                "company_name": f"sample nifty name {i}",
                "sector": "Information Technology",
                "year": 2023,
                "market_cap_cr": 25000 * i,
                "revenue_cr": 1000 * i,
                "net_profit_cr": 120 * i,
                "eps": 10 + i,
                "roe": 14 + i,
                "roce": 16 + i,
                "debt_equity": 0.4 + i / 20,
                "opm": 18.0,
                "dividend_yield": 1.2,
                "total_assets_cr": 5000 * i,
                "total_liabilities_cr": 3000 * i,
                "total_equity_cr": 2000 * i,
                "total_debt_cr": 800 * i,
                "cash_cr": 200 * i,
                "ocf_cr": 150 * i,
                "icf_cr": -40 * i,
                "fin_cf_cr": -20 * i,
                "free_cash_flow_cr": 90 * i,
            }
        )
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description="ETL extract stage")
    parser.add_argument("--source", type=str, default="", help="Path to incoming CSV/SQL export")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if args.source:
        src = Path(args.source)
        if not src.exists():
            raise SystemExit(f"Source not found: {src}")
        dest = RAW_DIR / f"import_{stamp}_{src.name}"
        shutil.copy2(src, dest)
        print(f"Copied raw extract to {dest}")
        return

    dest = RAW_DIR / f"sample_extract_{stamp}.csv"
    default_sample_frame().to_csv(dest, index=False)
    print(f"Wrote demo extract to {dest}")


if __name__ == "__main__":
    main()
