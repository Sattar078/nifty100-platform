"""
Core domain models for Nifty 100-style company financial intelligence.
"""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Company(models.Model):
    """Listed company metadata (Nifty 100 universe style)."""

    name = models.CharField(max_length=255)
    symbol = models.CharField(max_length=32, unique=True, db_index=True)
    sector = models.CharField(max_length=128, db_index=True)
    market_cap = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Market cap in INR crores (sample data convention).",
    )
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    logo_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["symbol"]
        indexes = [
            models.Index(fields=["sector", "symbol"]),
        ]

    def __str__(self) -> str:
        return f"{self.symbol} — {self.name}"


class FinancialYear(models.Model):
    """Fiscal year bucket for statements (calendar year for sample data)."""

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="financial_years",
    )
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1990), MaxValueValidator(2100)],
    )

    class Meta:
        ordering = ["-year"]
        constraints = [
            models.UniqueConstraint(fields=["company", "year"], name="uniq_company_year"),
        ]

    def __str__(self) -> str:
        return f"{self.company.symbol} FY{self.year}"


class ProfitLoss(models.Model):
    """
    P&L-derived KPIs used for screening and charts.
    Amounts in INR crores unless noted; ratios as percentages where applicable.
    """

    financial_year = models.OneToOneField(
        FinancialYear,
        on_delete=models.CASCADE,
        related_name="profit_loss",
    )
    revenue = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    net_profit = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    eps = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    roe = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    roce = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    debt_equity = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    opm = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    sales_growth = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    profit_growth = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    dividend_yield = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = "Profit & Loss"
        verbose_name_plural = "Profit & Loss"

    def __str__(self) -> str:
        return f"P&L {self.financial_year}"


class BalanceSheet(models.Model):
    """Balance sheet snapshot for leverage and scale context."""

    financial_year = models.OneToOneField(
        FinancialYear,
        on_delete=models.CASCADE,
        related_name="balance_sheet",
    )
    total_assets = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    total_liabilities = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    total_equity = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    total_debt = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    cash_and_equivalents = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    def __str__(self) -> str:
        return f"BS {self.financial_year}"


class CashFlow(models.Model):
    """Cash flow statement summary."""

    financial_year = models.OneToOneField(
        FinancialYear,
        on_delete=models.CASCADE,
        related_name="cash_flow",
    )
    operating_cash_flow = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    investing_cash_flow = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    financing_cash_flow = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    free_cash_flow = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name_plural = "Cash flows"

    def __str__(self) -> str:
        return f"CF {self.financial_year}"


class HealthScore(models.Model):
    """Composite health score (0–100) for dashboards."""

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="health_scores",
    )
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    computed_at = models.DateField()
    rationale = models.TextField(blank=True)

    class Meta:
        ordering = ["-computed_at"]
        get_latest_by = "computed_at"

    def __str__(self) -> str:
        return f"{self.company.symbol} score={self.score} @ {self.computed_at}"


class ProsCons(models.Model):
    """Bullet pros/cons shown on company detail (Screener-style)."""

    class Kind(models.TextChoices):
        PRO = "PRO", "Pro"
        CON = "CON", "Con"

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="pros_cons",
    )
    kind = models.CharField(max_length=3, choices=Kind.choices, db_index=True)
    text = models.CharField(max_length=512)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Pro / Con"
        verbose_name_plural = "Pros & Cons"
        ordering = ["kind", "sort_order", "id"]

    def __str__(self) -> str:
        return f"{self.kind} {self.company.symbol}: {self.text[:40]}"
