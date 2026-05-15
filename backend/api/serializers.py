"""
Serializers for company fundamentals and chart payloads.
"""
from rest_framework import serializers

from companies.models import (
    BalanceSheet,
    CashFlow,
    Company,
    FinancialYear,
    HealthScore,
    ProfitLoss,
    ProsCons,
)


class ProfitLossSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfitLoss
        fields = (
            "revenue",
            "net_profit",
            "eps",
            "roe",
            "roce",
            "debt_equity",
            "opm",
            "sales_growth",
            "profit_growth",
            "dividend_yield",
        )


class BalanceSheetSerializer(serializers.ModelSerializer):
    class Meta:
        model = BalanceSheet
        fields = (
            "total_assets",
            "total_liabilities",
            "total_equity",
            "total_debt",
            "cash_and_equivalents",
        )


class CashFlowSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashFlow
        fields = (
            "operating_cash_flow",
            "investing_cash_flow",
            "financing_cash_flow",
            "free_cash_flow",
        )


class FinancialYearSerializer(serializers.ModelSerializer):
    profit_loss = ProfitLossSerializer(read_only=True)
    balance_sheet = BalanceSheetSerializer(read_only=True)
    cash_flow = CashFlowSerializer(read_only=True)

    class Meta:
        model = FinancialYear
        fields = ("id", "year", "profit_loss", "balance_sheet", "cash_flow")


class HealthScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = HealthScore
        fields = ("score", "computed_at", "rationale")


class ProsConsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProsCons
        fields = ("kind", "text", "sort_order")


class CompanyListSerializer(serializers.ModelSerializer):
    """Lightweight row for list/screener endpoints."""

    latest_health_score = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = (
            "id",
            "name",
            "symbol",
            "sector",
            "market_cap",
            "website",
            "logo_url",
            "latest_health_score",
        )

    def get_latest_health_score(self, obj: Company):
        hs = getattr(obj, "latest_health_score", None)
        if hs is None:
            return None
        return {
            "score": getattr(hs, "score", None),
            "computed_at": getattr(hs, "computed_at", None),
            "rationale": getattr(hs, "rationale", "") or "",
        }


class CompanyDetailSerializer(serializers.ModelSerializer):
    financial_years = FinancialYearSerializer(many=True, read_only=True)
    health_scores = HealthScoreSerializer(many=True, read_only=True)
    pros_cons = ProsConsSerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = (
            "id",
            "name",
            "symbol",
            "sector",
            "market_cap",
            "description",
            "website",
            "logo_url",
            "financial_years",
            "health_scores",
            "pros_cons",
            "created_at",
            "updated_at",
        )
