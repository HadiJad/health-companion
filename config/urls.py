"""فایل اصلی مسیریابی پروژه Health Companion."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "مدیریت سلامت یار"
admin.site.site_title = "سلامت یار"
admin.site.index_title = "پنل مدیریت"

urlpatterns = [
    path("admin/", admin.site.urls),
    # تغییر زبان استاندارد جنگو (/i18n/setlang/)
    path("i18n/", include("django.conf.urls.i18n")),
    path("accounts/", include("apps.accounts.urls")),
    path("", include("apps.dashboard.urls")),
    path("track/", include("apps.tracking.urls")),
    path("reports/", include("apps.reports.urls")),
    path("biorhythm/", include("apps.biorhythm.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
