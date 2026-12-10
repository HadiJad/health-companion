"""
گزارش‌های مدل‌های ردیابی:
- FilterSet جداگانه برای هر مدل با فیلترهای بازه و مقادیر
- فیلتربرداری HTMX بدون رفرش صفحه (fallback کامل با GET معمولی)
- خروجی CSV برای همه ستون‌های جدول
- صفحه‌بندی روی همه جدول‌ها
"""

import csv

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View

from apps.localization.translations import translate

from .registry import REPORTS, _display, format_cell

PAGE_SIZE = 15


def _rows_for(conf, queryset) -> list[list[str]]:
    """محاسبه سلول‌های جدول (هم برای HTML و هم CSV) با فرمت فارسی."""
    columns = conf["columns"]
    rows = []
    for obj in queryset:
        cells = []
        for col in columns:
            if col["value"] is not None:
                cells.append(col["value"](obj))
            else:
                cells.append(format_cell(_display(obj, col["attr"]), col["fmt"]))
        rows.append(cells)
    return rows, columns


def _csv_response(conf, queryset) -> HttpResponse:
    """خروجی CSV با BOM برای نمایش صحیح فارسی در Excel."""
    rows, columns = _rows_for(conf, queryset)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{conf["csv_name"]}"'
    response.write("\ufeff")  # BOM
    writer = csv.writer(response)
    # سرصفحه و مقادیر ثابت (مثل «مصرف شد») هم مطابق زبان فعال ترجمه می‌شوند
    writer.writerow([translate(col["label"]) for col in columns])
    for row in rows:
        writer.writerow([translate(str(cell)) for cell in row])
    return response


class ReportIndexView(LoginRequiredMixin, View):
    """فهرست همه گزارش‌ها."""

    def get(self, request):
        reports = [{"slug": slug, "title": conf["title"]} for slug, conf in sorted(REPORTS.items())]
        return render(request, "reports/index.html", {"reports": reports})


class ReportView(LoginRequiredMixin, View):
    """یک صفحه گزارش عمومی — پیکربندی از apps/reports/registry.py.

    - GET: حالت عادی (و HTMX برای بدون رفرش)
    - POST: fallback بدون جاوااسکریپت (Progressive Enhancement) — همان خروجی کامل
    """

    def _csv_url(self, request, params) -> str:
        params = params.copy()
        params.pop("page", None)
        params.pop("csv", None)
        base_query = params.urlencode()
        return request.path + (("?" + base_query + "&") if base_query else "?") + "csv=1"

    def get(self, request, slug: str):
        conf = REPORTS[slug]
        filterset = conf["filter"](request.GET or None, queryset=conf["qs"](request.user))
        queryset = filterset.qs.distinct()

        # خروجی CSV همیشه در همین URL با ?csv=1 انجام می‌شود
        if request.GET.get("csv") in ("1", "true"):
            return _csv_response(conf, queryset)

        paginator = Paginator(queryset, PAGE_SIZE)
        page_obj = paginator.get_page(request.GET.get("page"))

        rows, columns = _rows_for(conf, page_obj.object_list)
        context = {
            "report_title": conf["title"],
            "filter_form": filterset.form,
            "rows": rows,
            "columns": columns,
            "page_obj": page_obj,
            "total_count": paginator.count,
            "csv_url": self._csv_url(request, request.GET),
            "hx_url": request.path,
        }
        if request.headers.get("HX-Request") == "true":
            return render(request, "reports/_panel.html", context)
        return render(request, "reports/report.html", context)

    def post(self, request, slug: str):
        """بدون جاوااسکریپت هم فیلتر کار می‌کند: POST → همان صفحهٔ کامل."""
        conf = REPORTS[slug]
        filterset = conf["filter"](request.POST or None, queryset=conf["qs"](request.user))
        queryset = filterset.qs.distinct()
        paginator = Paginator(queryset, PAGE_SIZE)
        page_obj = paginator.get_page(1)

        rows, columns = _rows_for(conf, page_obj.object_list)
        context = {
            "report_title": conf["title"],
            "filter_form": filterset.form,
            "rows": rows,
            "columns": columns,
            "page_obj": page_obj,
            "total_count": paginator.count,
            "csv_url": self._csv_url(request, request.POST),
            "hx_url": request.path,
        }
        if request.headers.get("HX-Request") == "true":
            return render(request, "reports/_panel.html", context)
        return render(request, "reports/report.html", context)
