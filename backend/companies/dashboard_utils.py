"""Helpers for dashboard-style pages (movers, sectors, coverage)."""
from __future__ import annotations

from django.db.models import Prefetch

from companies.models import Company, FinancialYear


def top_gainers_losers(limit: int = 5):
    """
    Rank companies by latest fiscal year's ``profit_growth`` (P&L).
    Returns two lists of dicts: ``{"company": Company, "pct": float}``.
    """
    prefetch = Prefetch(
        "financial_years",
        queryset=FinancialYear.objects.select_related("profit_loss").order_by("-year"),
    )
    rows: list[tuple[Company, float]] = []
    for company in Company.objects.prefetch_related(prefetch).only("id", "symbol", "name", "sector"):
        fys = list(company.financial_years.all())
        if not fys:
            continue
        pl = getattr(fys[0], "profit_loss", None)
        if not pl or pl.profit_growth is None:
            continue
        try:
            pg = float(pl.profit_growth)
        except (TypeError, ValueError):
            continue
        rows.append((company, pg))
    if not rows:
        return [], []
    by_desc = sorted(rows, key=lambda x: x[1], reverse=True)
    by_asc = sorted(rows, key=lambda x: x[1])
    gainers = [{"company": c, "pct": p} for c, p in by_desc[:limit]]
    losers = [{"company": c, "pct": p} for c, p in by_asc[:limit]]
    return gainers, losers


def sector_chips(limit: int = 20) -> list[str]:
    return list(
        Company.objects.values_list("sector", flat=True).distinct().order_by("sector")[:limit],
    )
