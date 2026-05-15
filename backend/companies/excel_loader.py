"""
Load Nifty / screener-style workbooks into Django models.

Expected files (place under ``data/raw/excel/`` by default):
  companies.xlsx, profitandloss.xlsx, balancesheet.xlsx, cashflow.xlsx,
  analysis.xlsx, prosandcons.xlsx, documents.xlsx

Column names are matched flexibly (case/spacing/punctuation-insensitive).
"""
from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pandas as pd
from django.db import transaction

from companies.models import (
    BalanceSheet,
    CashFlow,
    Company,
    FinancialYear,
    HealthScore,
    ProfitLoss,
    ProsCons,
)


def _norm_key(name: str) -> str:
    s = str(name).strip().lower()
    s = re.sub(r"[\s\-\(\)/]+", "_", s)
    s = re.sub(r"[^a-z0-9_]+", "", s)
    return s.strip("_") or "column"


def _col_index(df: pd.DataFrame) -> dict[str, str]:
    """First occurrence of each normalized header wins."""
    idx: dict[str, str] = {}
    for c in df.columns:
        k = _norm_key(c)
        if k not in idx:
            idx[k] = c
    return idx


def _get(row: pd.Series, col_index: dict[str, str], *aliases: str) -> Any:
    for a in aliases:
        k = _norm_key(a)
        if k in col_index:
            val = row[col_index[k]]
            if pd.notna(val) and str(val).strip() != "":
                return val
    return None


def _to_decimal(val: Any) -> Decimal | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        if isinstance(val, str):
            v = val.strip().replace(",", "").replace("%", "")
            if v == "" or v.lower() in ("nan", "na", "-", "—"):
                return None
            return Decimal(str(float(v)))
        return Decimal(str(float(val)))
    except (ValueError, TypeError, InvalidOperation, OverflowError):
        return None


def _to_int(val: Any) -> int | None:
    d = _to_decimal(val)
    if d is None:
        return None
    try:
        return int(d)
    except (ValueError, OverflowError):
        return None


def _parse_year(val: Any) -> int | None:
    """Accept integers, decimals, or strings like ``FY2024`` / ``2023-24``."""
    i = _to_int(val)
    if i is not None and 1990 <= i <= 2100:
        return i
    s = _to_str(val)
    if not s:
        return None
    m = re.findall(r"(20\d{2})", s)
    if m:
        return int(m[-1])
    return None


def _to_str(val: Any) -> str:
    if val is None or pd.isna(val):
        return ""
    return str(val).strip()


def _clean_symbol(val: Any) -> str:
    s = _to_str(val).upper().replace(" ", "")
    if "." in s:
        s = s.split(".")[0]
    return s[:32]


def _parse_date(val: Any) -> date | None:
    if val is None or pd.isna(val):
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    try:
        ts = pd.to_datetime(val, errors="coerce")
        if pd.isna(ts):
            return None
        return ts.date()
    except Exception:
        return None


def _read_excel(path: Path, sheet: str | int | None = 0) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(str(path))
    return pd.read_excel(path, sheet_name=sheet, engine="openpyxl")


def _resolve_workbook(directory: Path, filename: str) -> Path | None:
    """Exact path, or case-insensitive match inside *directory*."""
    direct = directory / filename
    if direct.exists():
        return direct
    want = filename.lower()
    if not directory.is_dir():
        return None
    for f in directory.iterdir():
        if f.is_file() and f.name.lower() == want:
            return f
    return None


def load_companies(df: pd.DataFrame) -> dict[str, Company]:
    """Return map upper(symbol) -> Company."""
    ci = _col_index(df)
    out: dict[str, Company] = {}
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "bse_code", "scrip_code", "security"))
        if not sym:
            continue
        name = _to_str(_get(row, ci, "name", "company_name", "company", "security_name", "stock"))
        if not name:
            name = sym
        sector = _to_str(_get(row, ci, "sector", "industry", "segment")) or "Unclassified"
        mcap = _to_decimal(
            _get(
                row,
                ci,
                "market_cap",
                "marketcap",
                "mcap",
                "market_cap_cr",
                "market_capitalization",
            )
        )
        desc = _to_str(_get(row, ci, "description", "about", "summary", "details"))
        web = _to_str(_get(row, ci, "website", "url", "web", "company_website"))
        logo = _to_str(_get(row, ci, "logo_url", "logo", "image_url", "icon_url"))
        obj, _ = Company.objects.update_or_create(
            symbol=sym,
            defaults={
                "name": name[:255],
                "sector": sector[:128],
                "market_cap": mcap,
                "description": desc,
                "website": web[:200] if web else "",
                "logo_url": logo[:200] if logo else "",
            },
        )
        out[sym] = obj
    return out


def _fy(company: Company, year: int) -> FinancialYear:
    fy, _ = FinancialYear.objects.get_or_create(company=company, year=year)
    return fy


def load_profit_loss(df: pd.DataFrame, companies: dict[str, Company]) -> int:
    ci = _col_index(df)
    n = 0
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if not sym or sym not in companies:
            continue
        year = _parse_year(_get(row, ci, "year", "fy", "fiscal_year", "financial_year", "period", "year_ending"))
        if year is None:
            continue
        fy = _fy(companies[sym], year)
        ProfitLoss.objects.update_or_create(
            financial_year=fy,
            defaults={
                "revenue": _to_decimal(_get(row, ci, "revenue", "sales", "total_income", "net_sales", "turnover")),
                "net_profit": _to_decimal(
                    _get(row, ci, "net_profit", "pat", "profit_after_tax", "net_income", "profit", "np")
                ),
                "eps": _to_decimal(_get(row, ci, "eps", "earnings_per_share")),
                "roe": _to_decimal(_get(row, ci, "roe", "return_on_equity", "roe_percent", "roe_pct")),
                "roce": _to_decimal(_get(row, ci, "roce", "return_on_capital_employed", "roce_percent")),
                "debt_equity": _to_decimal(
                    _get(row, ci, "debt_equity", "debt_to_equity", "d_e", "de_ratio", "debt_equity_ratio")
                ),
                "opm": _to_decimal(
                    _get(row, ci, "opm", "operating_profit_margin", "operating_margin", "opm_percent", "op_margin")
                ),
                "sales_growth": _to_decimal(
                    _get(row, ci, "sales_growth", "revenue_growth", "sales_growth_percent", "topline_growth")
                ),
                "profit_growth": _to_decimal(
                    _get(row, ci, "profit_growth", "pat_growth", "net_profit_growth", "bottomline_growth")
                ),
                "dividend_yield": _to_decimal(
                    _get(row, ci, "dividend_yield", "div_yield", "dy", "dividend_yield_percent")
                ),
            },
        )
        n += 1
    return n


def load_balance_sheet(df: pd.DataFrame, companies: dict[str, Company]) -> int:
    ci = _col_index(df)
    n = 0
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if not sym or sym not in companies:
            continue
        year = _parse_year(_get(row, ci, "year", "fy", "fiscal_year", "financial_year", "period"))
        if year is None:
            continue
        fy = _fy(companies[sym], year)
        BalanceSheet.objects.update_or_create(
            financial_year=fy,
            defaults={
                "total_assets": _to_decimal(_get(row, ci, "total_assets", "assets", "total_asset")),
                "total_liabilities": _to_decimal(
                    _get(row, ci, "total_liabilities", "liabilities", "total_liability")
                ),
                "total_equity": _to_decimal(
                    _get(row, ci, "total_equity", "shareholders_equity", "net_worth", "equity", "shareholder_funds")
                ),
                "total_debt": _to_decimal(_get(row, ci, "total_debt", "debt", "borrowings", "long_term_debt")),
                "cash_and_equivalents": _to_decimal(
                    _get(row, ci, "cash_and_equivalents", "cash", "cash_equivalents", "cash_bank")
                ),
            },
        )
        n += 1
    return n


def load_cash_flow(df: pd.DataFrame, companies: dict[str, Company]) -> int:
    ci = _col_index(df)
    n = 0
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if not sym or sym not in companies:
            continue
        year = _parse_year(_get(row, ci, "year", "fy", "fiscal_year", "financial_year", "period"))
        if year is None:
            continue
        fy = _fy(companies[sym], year)
        CashFlow.objects.update_or_create(
            financial_year=fy,
            defaults={
                "operating_cash_flow": _to_decimal(
                    _get(row, ci, "operating_cash_flow", "ocf", "cash_from_operations", "cfo")
                ),
                "investing_cash_flow": _to_decimal(
                    _get(row, ci, "investing_cash_flow", "icf", "cash_from_investing", "cfi")
                ),
                "financing_cash_flow": _to_decimal(
                    _get(row, ci, "financing_cash_flow", "fcf_fin", "cash_from_financing", "cff")
                ),
                "free_cash_flow": _to_decimal(_get(row, ci, "free_cash_flow", "fcf", "fcff")),
            },
        )
        n += 1
    return n


def load_analysis(df: pd.DataFrame, companies: dict[str, Company]) -> int:
    """Map analysis / health / score sheets to ``HealthScore``."""
    ci = _col_index(df)
    affected_ids = list(
        {companies[sym].pk for _, row in df.iterrows() if (sym := _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))) in companies}
    )
    if affected_ids:
        HealthScore.objects.filter(company_id__in=affected_ids).delete()

    n = 0
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if not sym or sym not in companies:
            continue
        raw_score = _to_decimal(_get(row, ci, "score", "health_score", "rating", "rank", "overall_score"))
        if raw_score is None:
            continue
        s = int(round(float(raw_score)))
        s = max(0, min(100, s))
        computed = _parse_date(_get(row, ci, "computed_at", "date", "as_on", "as_on_date", "period_end", "year_end"))
        if computed is None:
            computed = date.today()
        rationale = _to_str(
            _get(row, ci, "rationale", "analysis", "notes", "comment", "summary", "verdict", "description")
        )
        HealthScore.objects.create(
            company=companies[sym],
            score=s,
            computed_at=computed,
            rationale=rationale[:5000] if rationale else "",
        )
        n += 1
    return n


def _parse_kind(val: Any) -> str:
    s = _to_str(val).upper()
    if s in ("CON", "C", "CONS", "RISK", "NEGATIVE", "0", "FALSE", "NO"):
        return ProsCons.Kind.CON
    return ProsCons.Kind.PRO


def load_pros_cons(df: pd.DataFrame, companies: dict[str, Company], clear_existing: bool) -> int:
    ci = _col_index(df)
    syms: set[str] = set()
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if sym in companies:
            syms.add(sym)
    if clear_existing:
        ProsCons.objects.all().delete()
    elif syms:
        ProsCons.objects.filter(company__symbol__in=list(syms)).delete()

    n = 0
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if not sym or sym not in companies:
            continue
        text = _to_str(_get(row, ci, "text", "point", "bullet", "remark", "content", "pro", "con", "description"))
        if not text:
            continue
        kind = _parse_kind(_get(row, ci, "kind", "type", "category", "polarity", "is_pro"))
        order = _to_int(_get(row, ci, "sort_order", "order", "seq", "priority")) or 0
        ProsCons.objects.create(
            company=companies[sym],
            kind=kind,
            text=text[:512],
            sort_order=min(order, 32767),
        )
        n += 1
    return n


def load_documents(df: pd.DataFrame, companies: dict[str, Company]) -> int:
    """Append document links into ``Company.description`` (no new model)."""
    ci = _col_index(df)
    from collections import defaultdict

    lines: dict[str, list[str]] = defaultdict(list)
    for _, row in df.iterrows():
        sym = _clean_symbol(_get(row, ci, "symbol", "ticker", "nse_symbol", "company_symbol", "security"))
        if not sym or sym not in companies:
            continue
        title = _to_str(_get(row, ci, "title", "name", "document", "doc_type", "type"))
        url = _to_str(_get(row, ci, "url", "link", "href", "document_url", "file_url"))
        if url:
            line = f"- {title}: {url}" if title else f"- {url}"
            lines[sym].append(line)
    n = 0
    for sym, items in lines.items():
        c = companies.get(sym)
        if not c or not items:
            continue
        base = (c.description or "").rstrip()
        base = re.sub(r"\n## Documents\n[\s\S]*$", "", base, flags=re.MULTILINE).rstrip()
        block = "\n".join(["", "## Documents", *items])
        c.description = (base + block)[:100000]
        c.save(update_fields=["description", "updated_at"])
        n += len(items)
    return n


def load_all_from_dir(
    directory: Path,
    *,
    purge: bool,
    stdout_write,
) -> None:
    directory = Path(directory)
    names = {
        "companies": "companies.xlsx",
        "profitandloss": "profitandloss.xlsx",
        "balancesheet": "balancesheet.xlsx",
        "cashflow": "cashflow.xlsx",
        "analysis": "analysis.xlsx",
        "prosandcons": "prosandcons.xlsx",
        "documents": "documents.xlsx",
    }
    files: dict[str, Path | None] = {k: _resolve_workbook(directory, v) for k, v in names.items()}

    with transaction.atomic():
        if purge:
            Company.objects.all().delete()
            stdout_write("Purged existing companies and dependent rows.")

        cp = files["companies"]
        if cp is None:
            raise FileNotFoundError(
                f"Missing required companies.xlsx. Place all workbooks in: {directory.resolve()}"
            )

        df_c = _read_excel(cp)
        companies = load_companies(df_c)
        stdout_write(f"companies.xlsx: upserted {len(companies)} companies.")

        def run_rows(name: str, path: Path | None, fn) -> None:
            if path is None:
                stdout_write(f"{name}: skipped (not found).")
                return
            df_arg = _read_excel(path)
            count = fn(df_arg, companies)
            stdout_write(f"{name}: processed {count} row(s).")

        run_rows("profitandloss.xlsx", files["profitandloss"], load_profit_loss)
        run_rows("balancesheet.xlsx", files["balancesheet"], load_balance_sheet)
        run_rows("cashflow.xlsx", files["cashflow"], load_cash_flow)

        if files["analysis"] is not None:
            df_a = _read_excel(files["analysis"])
            n = load_analysis(df_a, companies)
            stdout_write(f"analysis.xlsx: created {n} health score row(s).")
        else:
            stdout_write("analysis.xlsx: skipped (not found).")

        if files["prosandcons"] is not None:
            df_p = _read_excel(files["prosandcons"])
            n = load_pros_cons(df_p, companies, clear_existing=purge)
            stdout_write(f"prosandcons.xlsx: created {n} pro/con row(s).")
        else:
            stdout_write("prosandcons.xlsx: skipped (not found).")

        if files["documents"] is not None:
            n = load_documents(_read_excel(files["documents"]), companies)
            stdout_write(f"documents.xlsx: appended {n} document link(s).")
        else:
            stdout_write("documents.xlsx: skipped (not found).")
