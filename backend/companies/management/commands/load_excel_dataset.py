"""
Load real datasets from ``data/raw/excel/*.xlsx`` into the database.

Place these files in the import directory (default: ``nifty100-platform/data/raw/excel/``):

  companies.xlsx (required)
  profitandloss.xlsx, balancesheet.xlsx, cashflow.xlsx
  analysis.xlsx, prosandcons.xlsx, documents.xlsx

See ``data/raw/excel/README.md`` for expected columns (flexible aliases supported).
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from companies.excel_loader import load_all_from_dir


class Command(BaseCommand):
    help = "Import companies and statements from Excel workbooks."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dir",
            type=str,
            default="",
            help="Folder containing the .xlsx files (default: <project>/data/raw/excel)",
        )
        parser.add_argument(
            "--purge",
            action="store_true",
            help="Delete all companies (and cascaded data) before import.",
        )

    def handle(self, *args, **options):
        base = Path(settings.BASE_DIR)
        if options["dir"]:
            directory = Path(options["dir"]).expanduser().resolve()
        else:
            directory = (base.parent / "data" / "raw" / "excel").resolve()

        self.stdout.write(f"Import directory: {directory}")
        try:
            load_all_from_dir(directory, purge=options["purge"], stdout_write=self.stdout.write)
        except FileNotFoundError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS("Excel import finished."))
