# Excel import (`load_excel_dataset`)

Put your workbooks **in this folder** with these **exact filenames** (lowercase):

| File | Required | Maps to |
|------|----------|---------|
| `companies.xlsx` | **Yes** | `Company` |
| `profitandloss.xlsx` | No | `ProfitLoss` (+ `FinancialYear`) |
| `balancesheet.xlsx` | No | `BalanceSheet` |
| `cashflow.xlsx` | No | `CashFlow` |
| `analysis.xlsx` | No | `HealthScore` |
| `prosandcons.xlsx` | No | `ProsCons` |
| `documents.xlsx` | No | Appends a `## Documents` section to `Company.description` |

## Column names (flexible)

Headers are matched **case-insensitive** after normalising spaces/punctuation (e.g. `Net Profit`, `net_profit`, `PAT` all work).

**Minimum for `companies.xlsx`**

- Symbol-like column: `symbol`, `ticker`, `nse_symbol`, `bse_code`, …
- Name: `name`, `company_name`, `company`, …
- Optional: `sector`, `market_cap`, `description`, `website`, `logo_url`

**Statement sheets** (`profitandloss`, `balancesheet`, `cashflow`)

- Symbol (same aliases as above)
- Year: `year`, `fy`, `fiscal_year`, `financial_year`, `period`, …
- Plus metric columns — see `backend/companies/excel_loader.py` for the full alias list (e.g. `revenue` / `sales`, `pat` / `net_profit`, `roe`, `total_assets`, `operating_cash_flow`, …).

**`analysis.xlsx`**

- `symbol`, numeric `score` (or `health_score`, `rating` — clamped 0–100)
- Optional: `computed_at` / `date` / `as_on`, `rationale` / `analysis` / `notes`

**`prosandcons.xlsx`**

- `symbol`, `text` (or `point`, `remark`, …)
- Optional `kind` / `type`: values like `PRO` / `CON` (default PRO)

**`documents.xlsx`**

- `symbol`, `url` (or `link`, `document_url`)
- Optional: `title`

## Command

From `nifty100-platform/backend/` with your virtualenv active:

```powershell
python manage.py load_excel_dataset --purge
```

`--purge` wipes existing companies first (recommended when switching from seed data to your files).

Custom folder:

```powershell
python manage.py load_excel_dataset --dir "D:\datasets\nifty"
```
