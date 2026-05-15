from django.urls import path

from .views import (
    CompanyChartsAPIView,
    CompanyDetailAPIView,
    CompanyListAPIView,
    SectorListAPIView,
    ScreenerAPIView,
)

urlpatterns = [
    path("companies/", CompanyListAPIView.as_view(), name="api-company-list"),
    path("company/<str:symbol>/", CompanyDetailAPIView.as_view(), name="api-company-detail"),
    path("company/<str:symbol>/charts/", CompanyChartsAPIView.as_view(), name="api-company-charts"),
    path("sectors/", SectorListAPIView.as_view(), name="api-sector-list"),
    path("screener/", ScreenerAPIView.as_view(), name="api-screener"),
]
