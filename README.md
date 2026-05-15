# Nifty 100 Analytics Platform

Production-style reference stack for screening and visualizing Nifty-style company fundamentals: **Django 4.2**, **Django REST Framework**, **PostgreSQL**, **Pandas** ETL, **Tailwind CSS** (CDN), and **Chart.js** dashboards.

> **Disclaimer:** Demo seed data is synthetic unless you load your own Excel files. Not investment advice.

## Import from Excel (your datasets)

1. Copy your workbooks into **`data/raw/excel/`** with these filenames:  
   **`companies.xlsx`** (required), **`profitandloss.xlsx`**, **`balancesheet.xlsx`**, **`cashflow.xlsx`**, **`analysis.xlsx`**, **`prosandcons.xlsx`**, **`documents.xlsx`**.
2. From **`backend/`** (after `pip install -r ..\requirements.txt`):

```powershell
python manage.py load_excel_dataset --purge
```

`--purge` removes existing companies and dependent rows before import (use when replacing seed data).  
Flexible column matching — see **`data/raw/excel/README.md`** and **`backend/companies/excel_loader.py`**.

Custom folder: `python manage.py load_excel_dataset --dir "D:\path\to\excel" --purge`

## Repository layout

```
nifty100-platform/
├── backend/           # Django project (`config`) + apps `companies`, `api`
├── etl/               # extract.py, transform.py, load.py
├── notebooks/         # Ad-hoc research (empty placeholder)
├── dashboards/        # Optional BI exports (empty placeholder)
├── data/
│   ├── raw/           # Raw CSV extracts + `raw/excel/` for .xlsx import
│   ├── clean/         # Transformed CSVs
│   └── exports/       # Report exports
├── docs/              # Additional documentation
├── requirements.txt
└── README.md
```

## Quick start (SQLite demo)

```powershell
cd nifty100-platform\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r ..\requirements.txt
copy ..\.env.example ..\.env   # optional; defaults work for SQLite if env not set
$env:USE_SQLITE="true"
python manage.py migrate
python manage.py seed_nifty100   # optional demo data; skip if using load_excel_dataset
python manage.py runserver
```

- Web UI: `http://127.0.0.1:8000/`
- API docs (Swagger): `http://127.0.0.1:8000/api/docs/`
- Admin: `http://127.0.0.1:8000/admin/` (create superuser first)

## PostgreSQL setup

1. Create database and role matching `.env.example`.
2. Set in `.env` (or environment):

```
USE_SQLITE=false
POSTGRES_DB=nifty100
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

3. Run migrations and seed as above (without `USE_SQLITE=true`).

## API surface

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/companies/` | Paginated list, `sector`, `min_roe`, `max_debt_equity`, `search`, etc. |
| GET | `/api/company/{symbol}/` | Full detail with statements, health scores, pros/cons |
| GET | `/api/company/{symbol}/charts/` | Chart.js-ready series |
| GET | `/api/sectors/` | Distinct sectors + counts |
| GET | `/api/screener/` | Same filters as company list (explicit route) |

OpenAPI schema: `GET /api/schema/`.

## ETL pipeline

From repository root:

```powershell
python etl/extract.py                     # writes demo CSV under data/raw
python etl/transform.py                   # picks latest raw CSV → data/clean
python etl/load.py --csv data\clean\...   # upserts via Django ORM
```

`extract.py --source path\to\file.csv` copies an external file into `data/raw/`.

## Django admin

Customized headers and inlines for companies, financial years, statements, health scores, and pros/cons.

## Tailwind & Chart.js

Templates load **Tailwind** and **Chart.js** from CDNs for fast local iteration. For strict CSP production deployments, vendor the assets into `backend/static/` and serve via `collectstatic`.

## Management commands

- `python manage.py seed_nifty100` — 100 synthetic companies, FY2019–FY2024.
- `python manage.py seed_nifty100 --purge` — reset universe.

## Common commands (cheat sheet)

```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

## License

MIT (sample project — adjust for your organization).
