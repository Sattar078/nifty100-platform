"""
Seed the database with 100 synthetic Nifty-style companies and 6 years of statements.

Usage:
    python manage.py seed_nifty100
    python manage.py seed_nifty100 --purge
"""
from __future__ import annotations

import random
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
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

SECTORS = [
    "Financial Services",
    "Information Technology",
    "Oil Gas & Consumable Fuels",
    "Fast Moving Consumer Goods",
    "Automobile and Auto Components",
    "Healthcare",
    "Capital Goods",
    "Consumer Services",
    "Metals & Mining",
    "Power",
    "Telecommunication",
    "Construction Materials",
    "Chemicals",
    "Consumer Durables",
    "Services",
]


class Command(BaseCommand):
    help = "Create 100 demo companies with multi-year financial statements."

    def add_arguments(self, parser):
        parser.add_argument(
            "--purge",
            action="store_true",
            help="Delete existing company graph before seeding.",
        )

    def handle(self, *args, **options):
        random.seed(42)
        if options["purge"]:
            Company.objects.all().delete()
            self.stdout.write(self.style.WARNING("Purged all companies."))

        if Company.objects.count() >= 100:
            self.stdout.write(self.style.WARNING("Already seeded (>=100 companies). Use --purge to reset."))
            return

        years = list(range(2019, 2025))

        with transaction.atomic():
            for idx in range(1, 101):
                symbol = f"NF{idx:03d}"
                sector = SECTORS[idx % len(SECTORS)]
                base_rev = random.uniform(800, 12000)
                company = Company.objects.create(
                    name=f"Nifty Sample Company {idx}",
                    symbol=symbol,
                    sector=sector,
                    market_cap=Decimal(str(round(random.uniform(5000, 450000), 2))),
                    description=(
                        f"Synthetic issuer #{idx} in {sector}. "
                        "Figures are random walks for UI/API demos only."
                    ),
                    website=f"https://example.com/{symbol.lower()}",
                    logo_url="",
                )

                prev_rev = None
                prev_pat = None
                last_roe = Decimal("0")
                for y in years:
                    growth = random.uniform(-0.05, 0.18)
                    base_rev *= 1 + growth
                    revenue = Decimal(str(round(base_rev, 2)))
                    pat = revenue * Decimal(str(round(random.uniform(0.06, 0.16), 4)))
                    eps = pat / Decimal("100")  # stylized shares outstanding
                    equity = revenue * Decimal(str(round(random.uniform(0.35, 0.75), 4)))
                    debt = equity * Decimal(str(round(random.uniform(0.05, 0.65), 4)))
                    roe = (pat / equity) * 100 if equity else Decimal("0")
                    roce = roe * Decimal(str(round(random.uniform(0.85, 1.15), 4)))
                    de = debt / equity if equity else Decimal("0")
                    opm = Decimal(str(round(random.uniform(10, 28), 2)))
                    sales_growth = (
                        ((revenue - prev_rev) / prev_rev) * 100 if prev_rev else Decimal("0")
                    )
                    profit_growth = (
                        ((pat - prev_pat) / prev_pat) * 100 if prev_pat else Decimal("0")
                    )
                    div_yield = Decimal(str(round(random.uniform(0, 3.5), 2)))

                    fy = FinancialYear.objects.create(company=company, year=y)
                    ProfitLoss.objects.create(
                        financial_year=fy,
                        revenue=revenue,
                        net_profit=pat.quantize(Decimal("0.01")),
                        eps=eps.quantize(Decimal("0.01")),
                        roe=roe.quantize(Decimal("0.01")),
                        roce=roce.quantize(Decimal("0.01")),
                        debt_equity=de.quantize(Decimal("0.01")),
                        opm=opm,
                        sales_growth=sales_growth.quantize(Decimal("0.01")),
                        profit_growth=profit_growth.quantize(Decimal("0.01")),
                        dividend_yield=div_yield,
                    )
                    BalanceSheet.objects.create(
                        financial_year=fy,
                        total_assets=(revenue * Decimal("1.8")).quantize(Decimal("0.01")),
                        total_liabilities=(revenue * Decimal("1.1")).quantize(Decimal("0.01")),
                        total_equity=equity.quantize(Decimal("0.01")),
                        total_debt=debt.quantize(Decimal("0.01")),
                        cash_and_equivalents=(revenue * Decimal("0.12")).quantize(Decimal("0.01")),
                    )
                    CashFlow.objects.create(
                        financial_year=fy,
                        operating_cash_flow=(pat * Decimal("1.05")).quantize(Decimal("0.01")),
                        investing_cash_flow=(-pat * Decimal("0.35")).quantize(Decimal("0.01")),
                        financing_cash_flow=(-pat * Decimal("0.12")).quantize(Decimal("0.01")),
                        free_cash_flow=(pat * Decimal("0.55")).quantize(Decimal("0.01")),
                    )
                    prev_rev = revenue
                    prev_pat = pat
                    last_roe = roe

                score = int(
                    max(35, min(92, round(float(last_roe) + random.uniform(-10, 25))))
                )
                HealthScore.objects.create(
                    company=company,
                    score=score,
                    computed_at=date(2025, 3, 31),
                    rationale="Composite of profitability, leverage, and growth (demo formula).",
                )

                ProsCons.objects.bulk_create(
                    [
                        ProsCons(
                            company=company,
                            kind=ProsCons.Kind.PRO,
                            text="Healthy operating margin profile in synthetic series.",
                            sort_order=1,
                        ),
                        ProsCons(
                            company=company,
                            kind=ProsCons.Kind.PRO,
                            text="Positive cash generation vs prior year in demo data.",
                            sort_order=2,
                        ),
                        ProsCons(
                            company=company,
                            kind=ProsCons.Kind.CON,
                            text="Leverage sensitivity — watch debt/equity in downturns.",
                            sort_order=1,
                        ),
                    ]
                )

        self.stdout.write(self.style.SUCCESS("Seeded 100 companies with FY2019–FY2024 statements."))
