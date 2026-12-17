"""ویوهای بخش «برنامه غذایی»: دریافت لیست غذاها، ساخت و نمایش جدول وعده‌ها."""
from __future__ import annotations

import calendar
from datetime import date

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView

from apps.jalali_utils import fa_weekday, jalali_input_date
from apps.localization.dates import is_english, local_date
from apps.localization.formatting import local_digits
from apps.localization.translations import tr

from .forms import MealPlanFoodsForm, MealPlanGenerateForm
from .meal_plan_service import (
    MEAL_LABELS,
    MEAL_TYPES,
    MIN_FOODS_PER_MEAL,
    MIN_UNIQUE_FOODS,
    MealPlanError,
    generate_meal_plan,
    matching_is_complete,
    plan_weeks,
)
from .models import MealPlan, MealPlanFood
from .views import OwnerDeleteView

MEAL_ICONS = {
    MealPlanFood.MealType.BREAKFAST: "🥞",
    MealPlanFood.MealType.LUNCH: "🍲",
    MealPlanFood.MealType.DINNER: "🍽️",
}


def format_date_numeric(day: date) -> str:
    """تاریخ عددی: شمسی با ارقام فارسی در فارسی، میلادی در انگلیسی."""
    if is_english():
        return day.strftime("%Y-%m-%d")
    return jalali_input_date(day)


def weekday_name(day: date) -> str:
    """نام روز هفته مطابق زبان فعال."""
    if is_english():
        return calendar.day_name[day.weekday()]
    return fa_weekday(day)


def format_range(start: date, end: date) -> str:
    """نمایش بازهٔ تاریخ برای عنوان‌ها و لیست برنامه‌ها."""
    separator = " – " if is_english() else " تا "
    return f"{format_date_numeric(start)}{separator}{format_date_numeric(end)}"


class MealPlanHomeView(LoginRequiredMixin, View):
    """صفحهٔ اصلی برنامه غذایی: فرم لیست غذاها + فرم ساخت برنامه + لیست برنامه‌ها."""

    template_name = "tracking/meal_plan_home.html"

    @staticmethod
    def _food_map(user) -> dict[str, list[str]]:
        food_map: dict[str, list[str]] = {meal_type: [] for meal_type in MEAL_TYPES}
        for food in user.meal_plan_foods.all():
            food_map.setdefault(food.meal_type, []).append(food.name)
        return food_map

    def _context(self, request, foods_form=None, generate_form=None) -> dict:
        food_map = self._food_map(request.user)
        if foods_form is None:
            foods_form = MealPlanFoodsForm(
                initial={
                    meal_type: "\n".join(food_map[meal_type])
                    for meal_type in MEAL_TYPES
                }
            )
        if generate_form is None:
            generate_form = MealPlanGenerateForm()

        unique_names = {name for names in food_map.values() for name in names}
        total_unique = len(unique_names)
        meal_stats = [
            {
                "key": meal_type,
                "icon": MEAL_ICONS[meal_type],
                "label": tr(MEAL_LABELS[meal_type]),
                "count": len(food_map[meal_type]),
                "enough": len(food_map[meal_type]) >= MIN_FOODS_PER_MEAL,
            }
            for meal_type in MEAL_TYPES
        ]
        food_columns = [
            {"field": foods_form[meal_type], "stat": stat}
            for meal_type, stat in zip(MEAL_TYPES, meal_stats)
        ]
        plan_rows = [
            {
                "plan": plan,
                "title": tr(plan.title),
                "period": tr(plan.get_period_type_display()),
                "range": format_range(plan.start_date, plan.end_date),
                "day_count": plan.day_count,
                "detail_url": reverse("tracking:meal_plan_detail", args=[plan.pk]),
                "delete_url": reverse("tracking:meal_plan_delete", args=[plan.pk]),
            }
            for plan in request.user.meal_plans.all()
        ]
        total_shortage = total_unique < MIN_UNIQUE_FOODS
        has_all_meals = all(food_map[meal_type] for meal_type in MEAL_TYPES)
        cannot_avoid_repeats = has_all_meals and not matching_is_complete(food_map)
        overlap_shortage = cannot_avoid_repeats and not total_shortage
        has_shortage = (
            any(not stat["enough"] for stat in meal_stats)
            or total_shortage
            or overlap_shortage
        )
        if is_english():
            shortage_title = (
                "⚠️ To avoid repeating any food anywhere in a week, each meal needs at least "
                "7 distinct foods and you need at least 21 distinct foods in total."
            )
            total_shortage_text = (
                f"Distinct foods total: {total_unique} of {MIN_UNIQUE_FOODS}"
            )
            overlap_shortage_text = (
                "The meal lists overlap too much; add more distinct foods to each meal to "
                "remove all repeats."
            )
        else:
            shortage_title = (
                "⚠️ برای اینکه هیچ غذایی در طول هفته (در هیچ وعده‌ای) تکرار نشود، هر وعده "
                f"به حداقل {local_digits(MIN_FOODS_PER_MEAL)} غذای مجزا و در مجموع به حداقل "
                f"{local_digits(MIN_UNIQUE_FOODS)} غذای مجزا نیاز دارد."
            )
            total_shortage_text = (
                f"مجموع غذاهای مجزا: {local_digits(total_unique)} از "
                f"{local_digits(MIN_UNIQUE_FOODS)}"
            )
            overlap_shortage_text = (
                "فهرست غذاهای وعده‌ها هم‌پوشانی زیادی دارد؛ برای حذف کامل تکرار، غذاهای "
                "بیشتری برای وعده‌ها ثبت کنید."
            )
        return {
            "nav_active": "meal_plan",
            "foods_form": foods_form,
            "food_columns": food_columns,
            "generate_form": generate_form,
            "meal_stats": meal_stats,
            "plans": plan_rows,
            "minimum_per_meal": MIN_FOODS_PER_MEAL,
            "minimum_total": MIN_UNIQUE_FOODS,
            "total_unique": total_unique,
            "total_shortage": total_shortage,
            "total_shortage_text": total_shortage_text,
            "overlap_shortage": overlap_shortage,
            "overlap_shortage_text": overlap_shortage_text,
            "has_shortage": has_shortage,
            "shortage_title": shortage_title,
        }

    def get(self, request):
        return render(request, self.template_name, self._context(request))

    def post(self, request):
        action = request.POST.get("action")
        if action == "foods":
            foods_form = MealPlanFoodsForm(request.POST)
            if foods_form.is_valid():
                foods_form.save(request.user)
                messages.success(request, "لیست غذاها با موفقیت ذخیره شد. 🍽️")
                return redirect("tracking:meal_plan")
            return render(
                request, self.template_name, self._context(request, foods_form=foods_form)
            )

        if action == "generate":
            generate_form = MealPlanGenerateForm(request.POST)
            if generate_form.is_valid():
                data = generate_form.cleaned_data
                custom_end = (
                    data.get("end_date")
                    if data["period_type"] == MealPlan.PeriodType.CUSTOM
                    else None
                )
                try:
                    plan, warnings = generate_meal_plan(
                        request.user,
                        data["period_type"],
                        data["anchor_date"],
                        custom_end,
                    )
                except MealPlanError as error:
                    generate_form.add_error(None, str(error))
                else:
                    messages.success(request, "برنامه غذایی با موفقیت ساخته شد. 🍽️")
                    for warning in warnings:
                        messages.warning(request, warning)
                    return redirect("tracking:meal_plan_detail", pk=plan.pk)
            return render(
                request,
                self.template_name,
                self._context(request, generate_form=generate_form),
            )

        return redirect("tracking:meal_plan")


class MealPlanDetailView(LoginRequiredMixin, DetailView):
    """نمایش جدول برنامه غذایی به تفکیک هفته، روز و وعده."""

    model = MealPlan
    template_name = "tracking/meal_plan_detail.html"
    context_object_name = "plan"

    def get_queryset(self):
        return MealPlan.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        plan = self.object
        today = timezone.localdate()
        weeks = []
        for week in plan_weeks(plan):
            days = []
            for item in week["days"]:
                day = item["date"]
                days.append(
                    {
                        "weekday": weekday_name(day),
                        "date_numeric": format_date_numeric(day),
                        "date_long": local_date(day),
                        "is_today": day == today,
                        "breakfast": item["meals"][MealPlanFood.MealType.BREAKFAST],
                        "lunch": item["meals"][MealPlanFood.MealType.LUNCH],
                        "dinner": item["meals"][MealPlanFood.MealType.DINNER],
                    }
                )
            weeks.append(
                {
                    "index": week["index"],
                    "range_display": format_range(week["start"], week["end"]),
                    "days": days,
                }
            )
        ctx.update(
            {
                "nav_active": "meal_plan",
                "weeks": weeks,
                "range_display": format_range(plan.start_date, plan.end_date),
                "delete_url": reverse("tracking:meal_plan_delete", args=[plan.pk]),
            }
        )
        return ctx


class MealPlanDeleteView(OwnerDeleteView):
    """حذف یک برنامه غذایی (فقط برای مالک)."""

    model = MealPlan
    list_url = "tracking:meal_plan"
    form_title = "حذف برنامه غذایی"
    delete_message = "برنامه غذایی حذف شد."
