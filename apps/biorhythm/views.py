"""ویوهای صفحهٔ مستقل بیوریتم: نمایش تحلیل، ذخیره/حذف تاریخ تولد شخص مقابل."""
from __future__ import annotations

from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from apps.localization.dates import local_date
from apps.localization.translations import tr

from .forms import ComparisonPersonForm
from .models import BiorhythmComparison
from .services import (
    CYCLE_BY_KEY,
    DEFAULT_FUTURE_DAYS,
    compare_biorhythms,
    cycle_options,
    education_content,
    parse_future_days,
    range_options,
    user_biorhythm_report,
)


class BiorhythmHomeView(LoginRequiredMixin, View):
    """صفحهٔ اصلی بیوریتم: نمودار و تحلیل کامل + مقایسه با شخص دیگر."""

    template_name = "biorhythm/home.html"

    @staticmethod
    def _params(source) -> tuple[int, str]:
        future_days = parse_future_days(source.get("future", DEFAULT_FUTURE_DAYS))
        selected_cycle = source.get("cycle") or "physical"
        if selected_cycle not in CYCLE_BY_KEY:
            selected_cycle = "physical"
        return future_days, selected_cycle

    @staticmethod
    def _redirect_url(future_days: int, selected_cycle: str) -> str:
        query = urlencode({"future": future_days, "cycle": selected_cycle})
        return f"{reverse('biorhythm:home')}?{query}"

    def _context(
        self,
        request,
        *,
        future_days: int,
        selected_cycle: str,
        comparison_form=None,
    ) -> dict:
        profile = getattr(request.user, "profile", None)
        birth_date = getattr(profile, "birth_date", None)
        comparison = BiorhythmComparison.objects.filter(user=request.user).first()

        report = (
            user_biorhythm_report(
                birth_date,
                future_days=future_days,
            )
            if birth_date
            else None
        )
        comparison_report = (
            compare_biorhythms(
                birth_date,
                comparison.birth_date,
                future_days=future_days,
                selected_cycle=selected_cycle,
                other_name=comparison.name,
            )
            if birth_date and comparison is not None
            else None
        )
        if comparison_form is None:
            comparison_form = ComparisonPersonForm(instance=comparison)

        ranges = [
            {**option, "selected": option["value"] == str(future_days)}
            for option in range_options()
        ]
        cycles = [
            {**option, "selected": option["value"] == selected_cycle}
            for option in cycle_options()
        ]
        return {
            "nav_active": "biorhythm",
            "today": timezone.localdate(),
            "today_display": local_date(timezone.localdate()),
            "profile": profile,
            "birth_date": birth_date,
            "report": report,
            "comparison": comparison,
            "comparison_form": comparison_form,
            "comparison_report": comparison_report,
            "selected_cycle": selected_cycle,
            "future_days": future_days,
            "range_options": ranges,
            "cycle_options": cycles,
            "education": education_content(),
            "biorhythm_i18n": {
                "percent_suffix": tr("٪"),
                "difference_label": tr("تفاوت (شما − شخص مقابل)"),
                "empty_chart": tr("داده‌ای برای نمایش نیست."),
            },
        }

    def get(self, request):
        future_days, selected_cycle = self._params(request.GET)
        return render(
            request,
            self.template_name,
            self._context(
                request,
                future_days=future_days,
                selected_cycle=selected_cycle,
            ),
        )

    def post(self, request):
        future_days, selected_cycle = self._params(request.POST)
        action = request.POST.get("action", "")

        if action == "save_comparison":
            comparison = BiorhythmComparison.objects.filter(user=request.user).first()
            form = ComparisonPersonForm(request.POST, instance=comparison)
            if form.is_valid():
                obj = form.save(commit=False)
                obj.user = request.user
                obj.save()
                messages.success(request, tr("تاریخ تولد شخص مقایسه ذخیره شد."))
                return redirect(self._redirect_url(future_days, selected_cycle))
            return render(
                request,
                self.template_name,
                self._context(
                    request,
                    future_days=future_days,
                    selected_cycle=selected_cycle,
                    comparison_form=form,
                ),
            )

        if action == "delete_comparison":
            deleted, _details = BiorhythmComparison.objects.filter(
                user=request.user
            ).delete()
            if deleted:
                messages.success(request, tr("تاریخ تولد شخص مقایسه حذف شد."))
            return redirect(self._redirect_url(future_days, selected_cycle))

        return redirect(self._redirect_url(future_days, selected_cycle))
