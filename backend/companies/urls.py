from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("companies/", views.company_list, name="company-list"),
    path("companies/<str:symbol>/", views.company_detail, name="company-detail"),
    path("compare/", views.compare, name="compare"),
    path("screener/", views.screener, name="screener"),
    path("sectors/", views.sector_list, name="sector-list"),
    path("sectors/detail/", views.sector_detail, name="sector-detail"),
]
