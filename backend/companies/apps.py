from django.apps import AppConfig
from django.contrib import admin


class CompaniesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "companies"

    def ready(self) -> None:
        admin.site.site_header = "Nifty100 Analytics Admin"
        admin.site.site_title = "Nifty100 Admin"
        admin.site.index_title = "Operations"
