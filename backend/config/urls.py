from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("", include("companies.urls")),
]

if settings.DEBUG:
    from pathlib import Path

    from django.conf.urls.static import static

    for d in settings.STATICFILES_DIRS:
        if Path(d).exists():
            urlpatterns += static(settings.STATIC_URL, document_root=d)
