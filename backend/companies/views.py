"""
Server-rendered dashboards (Django templates + Tailwind + Chart.js).
"""
from django.db.models import Count, IntegerField, OuterRef, Subquery
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from .dashboard_utils import sector_chips, top_gainers_losers
from .models import Company, HealthScore


def _annotate_latest_health(qs):
    latest_hs = (
        HealthScore.objects.filter(company_id=OuterRef("pk"))
        .order_by("-computed_at", "-id")
        .values("score")[:1]
    )
    return qs.annotate(
        latest_health_score=Subquery(latest_hs, output_field=IntegerField()),
    )


def home(request):
    tc = Company.objects.count()
    sector_count = Company.objects.values("sector").distinct().count()
    top_sector = (
        Company.objects.values("sector")
        .annotate(n=Count("id"))
        .order_by("-n")
        .first()
    )
    with_health = Company.objects.filter(health_scores__isnull=False).distinct().count()
    health_coverage_pct = round(100 * with_health / max(1, tc))
    gainers, losers = top_gainers_losers(5)
    chips = sector_chips(18)
    return render(
        request,
        "home.html",
        {
            "company_count": tc,
            "sector_count": sector_count,
            "top_sector": top_sector,
            "health_coverage_pct": health_coverage_pct,
            "top_gainers": gainers,
            "top_losers": losers,
            "sector_chips": chips,
        },
    )


def about(request):
    return render(
        request,
        "about.html",
        {
            "company_count": Company.objects.count(),
        },
    )


def company_list(request):
    sector = request.GET.get("sector")
    qs = _annotate_latest_health(Company.objects.all()).order_by("symbol")
    if sector:
        qs = qs.filter(sector__iexact=sector)
    return render(
        request,
        "company_list.html",
        {
            "companies": qs,
            "active_sector": sector or "",
            "all_sectors": sector_chips(200),
        },
    )


def company_detail(request, symbol: str):
    company = get_object_or_404(Company.objects.all(), symbol=symbol.upper())
    latest_score = company.health_scores.order_by("-computed_at", "-id").first()
    pros = company.pros_cons.filter(kind="PRO")
    cons = company.pros_cons.filter(kind="CON")
    financial_years = company.financial_years.select_related(
        "profit_loss",
        "balance_sheet",
        "cash_flow",
    ).order_by("-year")
    return render(
        request,
        "company_detail.html",
        {
            "company": company,
            "latest_score": latest_score,
            "health_score_display": latest_score.score if latest_score else None,
            "pros": pros,
            "cons": cons,
            "financial_years": financial_years,
        },
    )


def compare(request):
    raw = request.GET.get("symbols", "")
    symbols = [s.strip().upper() for s in raw.split(",") if s.strip()]
    symbols = symbols[:8]
    companies = list(
        _annotate_latest_health(Company.objects.filter(symbol__in=symbols)).order_by("symbol"),
    )
    return render(
        request,
        "compare.html",
        {
            "companies": companies,
            "symbols_joined": ",".join(symbols),
        },
    )


def screener(request):
    """HTML screener mirroring key API query params."""

    qs = _annotate_latest_health(Company.objects.all()).order_by("symbol")
    sector = request.GET.get("sector")
    min_roe = request.GET.get("min_roe")
    max_de = request.GET.get("max_debt_equity")
    min_mc = request.GET.get("min_market_cap")

    if sector:
        qs = qs.filter(sector__iexact=sector)
    if min_roe:
        qs = qs.filter(financial_years__profit_loss__roe__gte=min_roe).distinct()
    if max_de:
        qs = qs.filter(financial_years__profit_loss__debt_equity__lte=max_de).distinct()
    if min_mc:
        qs = qs.filter(market_cap__gte=min_mc)

    return render(
        request,
        "screener.html",
        {
            "companies": qs[:200],
            "sector": sector or "",
            "min_roe": min_roe or "",
            "max_debt_equity": max_de or "",
            "min_market_cap": min_mc or "",
            "all_sectors": sector_chips(200),
        },
    )


def sector_list(request):
    rows = (
        Company.objects.values("sector")
        .annotate(c=Count("id"))
        .order_by("sector")
    )
    return render(request, "sector_list.html", {"sectors": rows})


def sector_detail(request):
    name = request.GET.get("name")
    if not name:
        raise Http404("Missing sector name")
    qs = Company.objects.filter(sector__iexact=name).order_by("symbol")
    if not qs.exists():
        raise Http404("Sector not found")
    return render(
        request,
        "sector_detail.html",
        {"sector": name, "companies": qs},
    )
