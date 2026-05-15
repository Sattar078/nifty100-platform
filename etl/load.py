"""
load.py — Load cleaned CSV rows into PostgreSQL via Django ORM.

Usage (from repo root):
    python etl/load.py --csv data/clean/clean_sample_extract_*.csv

Requires `DJANGO_SETTINGS_MODULE` (set below for convenience).
"""
from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal
from pathlib import Path

import django
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from companies.models import (  # noqa: E402
    BalanceSheet,
    CashFlow,
    Company,
    FinancialYear,
    ProfitLoss,
)


def to_dec(v):
    if pd.isna(v):
        return None
    return Decimal(str(round(float(v), 4)))


def main():
    parser = argparse.ArgumentParser(description="ETL load stage (Django ORM)")
    parser.add_argument("--csv", type=str, required=True, help="Path to cleaned CSV")
    args = parser.parse_args()

    path = Path(args.csv)
    if not path.exists():
        raise SystemExit(f"CSV not found: {path}")

    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]

    required = {"company_symbol", "company_name", "sector", "year"}
    if not required.issubset(set(df.columns)):
        raise SystemExit(
            f"Cleaned CSV must include columns {sorted(required)} — got {list(df.columns)}"
        )

    created = 0
    for sym, g in df.groupby("company_symbol"):
        sym = str(sym).upper().strip()
        first = g.sort_values("year").iloc[0]
        company, _ = Company.objects.update_or_create(
            symbol=sym,
            defaults={
                "name": str(first["company_name"]),
                "sector": str(first["sector"]),
                "market_cap": to_dec(first["market_cap_cr"]) if "market_cap_cr" in g.columns else None,
                "description": str(first.get("description", "") or ""),
                "website": str(first.get("website", "") or ""),
                "logo_url": str(first.get("logo_url", "") or ""),
            },
        )

        for _, row in g.sort_values("year").iterrows():
            year = int(row["year"])
            fy, _ = FinancialYear.objects.get_or_create(company=company, year=year)

            pl_defaults = {
                "revenue": to_dec(row.get("revenue_cr")),
                "net_profit": to_dec(row.get("net_profit_cr")),
                "eps": to_dec(row.get("eps")),
                "roe": to_dec(row.get("roe")),
                "roce": to_dec(row.get("roce")),
                "debt_equity": to_dec(row.get("debt_equity")),
                "opm": to_dec(row.get("opm")),
                "sales_growth": to_dec(row.get("sales_growth_pct")),
                "profit_growth": to_dec(row.get("profit_growth_pct")),
                "dividend_yield": to_dec(row.get("dividend_yield")),
            }
            ProfitLoss.objects.update_or_create(financial_year=fy, defaults=pl_defaults)

            bs_defaults = {
                "total_assets": to_dec(row.get("total_assets_cr")),
                "total_liabilities": to_dec(row.get("total_liabilities_cr")),
                "total_equity": to_dec(row.get("total_equity_cr")),
                "total_debt": to_dec(row.get("total_debt_cr")),
                "cash_and_equivalents": to_dec(row.get("cash_cr")),
            }
            BalanceSheet.objects.update_or_create(financial_year=fy, defaults=bs_defaults)

            cf_defaults = {
                "operating_cash_flow": to_dec(row.get("ocf_cr")),
                "investing_cash_flow": to_dec(row.get("icf_cr")),
                "financing_cash_flow": to_dec(row.get("fin_cf_cr")),
                "free_cash_flow": to_dec(row.get("free_cash_flow_cr")),
            }
            CashFlow.objects.update_or_create(financial_year=fy, defaults=cf_defaults)
            created += 1

    print(f"Upserted rows for {df['company_symbol'].nunique()} companies ({created} statement rows).")


if __name__ == "__main__":
    main()
