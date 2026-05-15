"""
DRF views: companies, charts, sectors, screener.
"""
from django.db.models import OuterRef, Subquery
from django_filters import rest_framework as filters
from rest_framework import generics, views
from rest_framework.response import Response

from companies.models import Company, FinancialYear, HealthScore

from .serializers import CompanyDetailSerializer, CompanyListSerializer


class CompanyFilter(filters.FilterSet):
    """Filters for company list and screener."""

    sector = filters.CharFilter(field_name="sector", lookup_expr="iexact")
    sector_in = filters.BaseInFilter(field_name="sector", lookup_expr="in")
    symbol = filters.CharFilter(field_name="symbol", lookup_expr="iexact")
    search_name = filters.CharFilter(field_name="name", lookup_expr="icontains")

    min_market_cap = filters.NumberFilter(field_name="market_cap", lookup_expr="gte")
    max_market_cap = filters.NumberFilter(field_name="market_cap", lookup_expr="lte")

    min_roe = filters.NumberFilter(method="filter_min_roe")
    max_roe = filters.NumberFilter(method="filter_max_roe")
    min_roce = filters.NumberFilter(method="filter_min_roce")
    max_debt_equity = filters.NumberFilter(method="filter_max_debt_equity")

    class Meta:
        model = Company
        fields = ["sector", "symbol"]

    def filter_min_roe(self, queryset, name, value):
        if value is None:
            return queryset
        return queryset.filter(
            financial_years__profit_loss__roe__gte=value,
        ).distinct()

    def filter_max_roe(self, queryset, name, value):
        if value is None:
            return queryset
        return queryset.filter(
            financial_years__profit_loss__roe__lte=value,
        ).distinct()

    def filter_min_roce(self, queryset, name, value):
        if value is None:
            return queryset
        return queryset.filter(
            financial_years__profit_loss__roce__gte=value,
        ).distinct()

    def filter_max_debt_equity(self, queryset, name, value):
        if value is None:
            return queryset
        return queryset.filter(
            financial_years__profit_loss__debt_equity__lte=value,
        ).distinct()


def company_queryset_with_financials():
    from django.db.models import Prefetch

    fy_prefetch = Prefetch(
        "financial_years",
        queryset=FinancialYear.objects.select_related(
            "profit_loss",
            "balance_sheet",
            "cash_flow",
        ).order_by("-year"),
    )
    return (
        Company.objects.select_related()
        .prefetch_related(
            fy_prefetch,
            "health_scores",
            "pros_cons",
        )
        .order_by("symbol")
    )


def annotate_latest_health(qs):
    latest_hs = HealthScore.objects.filter(company_id=OuterRef("pk")).order_by(
        "-computed_at",
        "-id",
    )
    return qs.annotate(
        _latest_hs_score=Subquery(latest_hs.values("score")[:1]),
        _latest_hs_date=Subquery(latest_hs.values("computed_at")[:1]),
        _latest_hs_rationale=Subquery(latest_hs.values("rationale")[:1]),
    )


def attach_latest_health_scores(companies):
    """Attach a lightweight `latest_health_score` for `CompanyListSerializer`."""
    for c in companies:
        score = getattr(c, "_latest_hs_score", None)
        if score is None:
            c.latest_health_score = None
        else:
            stub = type("LatestHealth", (), {})()
            stub.score = score
            stub.computed_at = getattr(c, "_latest_hs_date", None)
            stub.rationale = getattr(c, "_latest_hs_rationale", None) or ""
            c.latest_health_score = stub


class CompanyListAPIView(generics.ListAPIView):
    serializer_class = CompanyListSerializer
    filterset_class = CompanyFilter
    search_fields = ["symbol", "name", "sector"]

    def get_queryset(self):
        return annotate_latest_health(Company.objects.all().order_by("symbol"))

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            attach_latest_health_scores(page)
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        rows = list(queryset)
        attach_latest_health_scores(rows)
        serializer = self.get_serializer(rows, many=True)
        return Response(serializer.data)


class ScreenerAPIView(CompanyListAPIView):
    """Explicit screener route; shares filters and payload with `/api/companies/`."""


class CompanyDetailAPIView(generics.RetrieveAPIView):
    serializer_class = CompanyDetailSerializer
    lookup_field = "symbol"
    lookup_url_kwarg = "symbol"

    def get_queryset(self):
        return company_queryset_with_financials()

    def get_object(self):
        symbol = self.kwargs["symbol"].upper()
        return generics.get_object_or_404(self.get_queryset(), symbol=symbol)


class CompanyChartsAPIView(views.APIView):
    """
    Chart.js friendly series derived from `ProfitLoss` and `BalanceSheet`.
    Years ascending for typical chart rendering.
    """

    def get(self, request, symbol, *args, **kwargs):
        sym = symbol.upper()
        company = generics.get_object_or_404(Company.objects.all(), symbol=sym)
        years = (
            FinancialYear.objects.filter(company=company)
            .select_related("profit_loss", "balance_sheet")
            .order_by("year")
        )

        labels = []
        revenue = []
        net_profit = []
        eps = []
        opm = []
        debt = []
        equity = []

        for fy in years:
            labels.append(str(fy.year))
            pl = getattr(fy, "profit_loss", None)
            bs = getattr(fy, "balance_sheet", None)
            revenue.append(float(pl.revenue) if pl and pl.revenue is not None else None)
            net_profit.append(float(pl.net_profit) if pl and pl.net_profit is not None else None)
            eps.append(float(pl.eps) if pl and pl.eps is not None else None)
            opm.append(float(pl.opm) if pl and pl.opm is not None else None)
            td = float(bs.total_debt) if bs and bs.total_debt is not None else None
            te = float(bs.total_equity) if bs and bs.total_equity is not None else None
            debt.append(td)
            equity.append(te)

        # Reverse all lists to display most recent year on the right (newest trend direction)
        labels.reverse()
        revenue.reverse()
        net_profit.reverse()
        eps.reverse()
        opm.reverse()
        debt.reverse()
        equity.reverse()

        payload = {
            "symbol": company.symbol,
            "name": company.name,
            "labels": labels,
            "datasets": {
                "revenue_crores": revenue,
                "net_profit_crores": net_profit,
                "eps": eps,
                "opm_percent": opm,
                "total_debt_crores": debt,
                "total_equity_crores": equity,
            },
        }
        return Response(payload)


class SectorListAPIView(views.APIView):
    def get(self, request, *args, **kwargs):
        sectors = (
            Company.objects.order_by("sector")
            .values_list("sector", flat=True)
            .distinct()
        )
        data = [{"name": s, "company_count": Company.objects.filter(sector=s).count()} for s in sectors]
        return Response({"results": data})
