"""مسیرهای داشبورد — شامل sw.js (سرویس‌ورکر) در ریشه برای اسکوپ کامل."""

from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.urls import path

from . import views


def service_worker(request):
    """عرض sw.js از ریشه دامنه (باید در ریشه باشد تا اسکوپ همه صفحات را بگیرد)."""
    sw_file = settings.STATIC_ROOT / "sw.js"
    if not sw_file.exists():
        sw_file = settings.BASE_DIR / "static" / "sw.js"
    try:
        content = Path(sw_file).read_bytes()
    except OSError:
        content = b"// service worker file not found"
    response = HttpResponse(content, content_type="application/javascript; charset=utf-8")
    response["Cache-Control"] = "no-cache"  # مرورگر هر بار نسخه تازه را ببیند
    return response


app_name = "dashboard"

urlpatterns = [
    path("", views.DashboardHomeView.as_view(), name="home"),
    path("data.json", views.ChartDataView.as_view(), name="data"),
    path("manifest.json", views.manifest, name="manifest"),
    path("offline/", views.OfflineView.as_view(), name="offline"),
    path("sw.js", service_worker, name="sw"),
]
