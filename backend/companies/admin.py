"""
Django admin tailored for company and financial data operations.
"""
from django.contrib import admin

from .models import (
    BalanceSheet,
    CashFlow,
    Company,
    FinancialYear,
    HealthScore,
    ProfitLoss,
    ProsCons,
)


class ProfitLossInline(admin.StackedInline):
    model = ProfitLoss
    extra = 0


class BalanceSheetInline(admin.StackedInline):
    model = BalanceSheet
    extra = 0


class CashFlowInline(admin.StackedInline):
    model = CashFlow
    extra = 0


class FinancialYearInline(admin.TabularInline):
    model = FinancialYear
    extra = 0
    show_change_link = True


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("symbol", "name", "sector", "market_cap", "updated_at")
    list_filter = ("sector",)
    search_fields = ("symbol", "name")
    ordering = ("symbol",)
    inlines = (FinancialYearInline,)


class ProfitLossAdminInline(admin.StackedInline):
    model = ProfitLoss
    extra = 0


class BalanceSheetAdminInline(admin.StackedInline):
    model = BalanceSheet
    extra = 0


class CashFlowAdminInline(admin.StackedInline):
    model = CashFlow
    extra = 0


@admin.register(FinancialYear)
class FinancialYearAdmin(admin.ModelAdmin):
    list_display = ("company", "year")
    list_filter = ("year",)
    search_fields = ("company__symbol", "company__name")
    inlines = (ProfitLossAdminInline, BalanceSheetAdminInline, CashFlowAdminInline)


@admin.register(ProfitLoss)
class ProfitLossAdmin(admin.ModelAdmin):
    list_display = (
        "financial_year",
        "revenue",
        "net_profit",
        "eps",
        "roe",
        "roce",
        "debt_equity",
        "opm",
    )
    search_fields = ("financial_year__company__symbol",)


@admin.register(BalanceSheet)
class BalanceSheetAdmin(admin.ModelAdmin):
    list_display = ("financial_year", "total_assets", "total_debt", "total_equity")
    search_fields = ("financial_year__company__symbol",)


@admin.register(CashFlow)
class CashFlowAdmin(admin.ModelAdmin):
    list_display = (
        "financial_year",
        "operating_cash_flow",
        "investing_cash_flow",
        "financing_cash_flow",
        "free_cash_flow",
    )
    search_fields = ("financial_year__company__symbol",)


@admin.register(HealthScore)
class HealthScoreAdmin(admin.ModelAdmin):
    list_display = ("company", "score", "computed_at")
    list_filter = ("computed_at",)
    search_fields = ("company__symbol", "company__name")
    date_hierarchy = "computed_at"


@admin.register(ProsCons)
class ProsConsAdmin(admin.ModelAdmin):
    list_display = ("company", "kind", "text", "sort_order")
    list_filter = ("kind",)
    search_fields = ("company__symbol", "text")
