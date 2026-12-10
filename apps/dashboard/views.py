"""ویوهای داشبورد: صفحه اصلی، داده JSON نمودارها، سرویس‌ورکر و صفحه آفلاین."""

import logging
from pathlib import Path

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from apps.localization.dates import local_date

from .services import dashboard_chart_data, health_score, today_summary

logger = logging.getLogger(__name__)


class DashboardHomeView(LoginRequiredMixin, TemplateView):
    """داشبورد اصلی پس از ورود."""

    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        summary = today_summary(user)

        goal = summary["water_goal_ml"] or 2000
        calorie_goal = summary["calorie_goal"] or 2000
        summary["water_pct"] = min(100, round(summary["water_ml"] / goal * 100)) if goal else 0
        summary["calorie_pct"] = min(100, round(summary["calories"] / calorie_goal * 100)) if calorie_goal else 0
        summary["exercise_pct"] = min(100, round(summary["exercise_minutes"] / 30 * 100))
        summary["sleep_pct"] = min(100, round(summary["sleep_hours"] / 8 * 100)) if summary["sleep_hours"] else 0

        ctx["summary"] = summary
        ctx["score"] = health_score(user)
        ctx["today_jalali"] = local_date(timezone.localtime())
        ctx["greeting_name"] = user.get_full_name() or user.username
        return ctx


class ChartDataView(LoginRequiredMixin, View):
    """نقطه پایان JSON داده نمودارها — صفحه سبک رندر می‌شود و داده را جدا می‌گیرد."""

    def get(self, request, *args, **kwargs):
        return JsonResponse(dashboard_chart_data(request.user))


class OfflineView(TemplateView):
    """صفحه ذخیره‌نشده آفلاین برای Service Worker (پیش‌کشی در نصب)."""

    template_name = "offline.html"
