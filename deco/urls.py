from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import path, include
from catalog.sitemaps import sitemaps

urlpatterns = [path("admin/", admin.site.urls), path("sitemap.xml", sitemap, {"sitemaps": sitemaps}), path("", include("catalog.urls"))]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
