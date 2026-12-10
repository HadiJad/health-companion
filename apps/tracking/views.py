"""
CRUD همه مدل‌های ردیابی با Class-Based Viewها.

قاعده طلایی: همه views از OwnerQuerysetMixin عبور می‌کنند تا querysetهای
همیشه با فیلتر user=self.request.user خوانده شوند؛ کاربر در هیچ صورتی
داده کاربر دیگری را نمی‌بیند (تلاش برای دسترسی به رکورد دیگری → 404).
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import transaction
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.localization.dates import is_english, local_datetime
from apps.localization.formatting import local_digits, local_number
from apps.localization.translations import tr

from .forms import (
    ExerciseEntryForm,
    FoodEntryForm,
    FoodItemFormSet,
    IngredientForm,
    SleepEntryForm,
    StressEntryForm,
    SupplementEntryForm,
    WaterEntryForm,
    WeightEntryForm,
)
from .models import (
    ExerciseLog,
    FoodLog,
    Ingredient,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)


# ---------------------------------------------------------------------------
# میکس‌های مشترک
# ---------------------------------------------------------------------------
class OwnerQuerysetMixin(LoginRequiredMixin):
    """
    احراز هویت + مالکیت: queryset فقط رکوردهای کاربر جاری را برمی‌گرداند.
    با UpdateView/DeleteView باعث ۴۰۴ برای رکورد کاربران دیگر می‌شود.
    """

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class ContextTitlesMixin:
    """عنوان کارت فرم/حذف و لینک بازگشت به لیست."""

    form_title = ""
    list_url = None
    template_name = "tracking/object_form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form_title"] = self.form_title
        ctx["cancel_url"] = reverse_lazy(self.list_url)
        return ctx


class SaveMessagesMixin:
    """پیام موفقیت فارسی پس از ذخیره فرم."""

    success_message = "با موفقیت ثبت شد."

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, self.success_message)
        return response


class OwnerDeleteView(ContextTitlesMixin, OwnerQuerysetMixin, DeleteView):
    """حذف رکورد — فقط برای کاربر مالک."""

    template_name = "tracking/object_delete.html"

    def get_success_url(self):
        # زیرکلاس‌ها list_url را برای عنوان/لینک بازگشت مشخص می‌کنند
        return reverse(self.list_url)

    def form_valid(self, form):
        messages.success(self.request, getattr(self, "delete_message", "رکورد حذف شد."))
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# ساخت سلول‌های جدول لیست‌ها
# ---------------------------------------------------------------------------
def cell(text, suffix="", cls=""):
    return {"text": text, "suffix": suffix, "cls": cls}


def num_cell(value, suffix="", digits=None):
    if value is None or value == "":
        return cell("—")
    return cell(local_number(value, digits), suffix=suffix)


def badge_cell(text, color):
    return {"text": text, "suffix": "", "cls": "badge-soft " + color}


class TableListMixin(ListView):
    """
    لیست همگانی با ستون‌ها و ردیف‌های دیکشنری‌محور.
    زیرکلاس مشخص می‌کند: table_title, columns, row_builder, create_url_name, create_label
    """

    template_name = "tracking/object_list.html"
    paginate_by = 20
    columns: list = []
    create_label = "+ رکورد جدید"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        rows = [self.row_builder(obj) for obj in ctx["object_list"]]
        ctx["table"] = {
            "title": self.table_title,
            "columns": self.columns,
            "rows": rows,
            "create_url": reverse(self.create_url_name),
            "create_label": self.create_label,
        }
        return ctx


# ---------------------------------------------------------------------------
# وزن
# ---------------------------------------------------------------------------
class WeightListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = WeightLog
    table_title = "⚖️ ثبت‌های وزن"
    create_url_name = "tracking:weight_create"
    create_label = "+ وزن جدید"
    columns = [{"label": "زمان"}, {"label": "وزن"}, {"label": "BMI"}]

    def get_queryset(self):
        return super().get_queryset().select_related("user__profile")

    @staticmethod
    def row_builder(obj: WeightLog):
        return {
            "cells": [
                cell(local_datetime(obj.measured_at)),
                num_cell(obj.weight_kg, suffix="کیلوگرم"),
                num_cell(float(obj.bmi) if obj.bmi is not None else None, digits=1),
            ],
            "edit_url": reverse("tracking:weight_update", args=[obj.pk]),
            "delete_url": reverse("tracking:weight_delete", args=[obj.pk]),
        }


class WeightCreateView(SaveMessagesMixin, ContextTitlesMixin, OwnerQuerysetMixin, CreateView):
    model = WeightLog
    form_class = WeightEntryForm
    success_url = reverse_lazy("tracking:weight_list")
    form_title = "⚖️ ثبت وزن جدید"
    list_url = "tracking:weight_list"
    success_message = "وزن شما با موفقیت ثبت شد. 👍"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class WeightUpdateView(ContextTitlesMixin, SaveMessagesMixin, OwnerQuerysetMixin, UpdateView):
    model = WeightLog
    form_class = WeightEntryForm
    success_url = reverse_lazy("tracking:weight_list")
    form_title = "⚖️ ویرایش ثبت وزن"
    list_url = "tracking:weight_list"
    success_message = "ثبت وزن ویرایش شد."


class WeightDeleteView(OwnerDeleteView):
    model = WeightLog
    list_url = "tracking:weight_list"
    form_title = "حذف ثبت وزن"
    delete_message = "ثبت وزن حذف شد."


# ---------------------------------------------------------------------------
# آب
# ---------------------------------------------------------------------------
class WaterListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = WaterLog
    table_title = "💧 ثبت‌های آب"
    create_url_name = "tracking:water_create"
    create_label = "+ آب جدید"
    columns = [{"label": "زمان"}, {"label": "مقدار"}]

    @staticmethod
    def row_builder(obj: WaterLog):
        return {
            "cells": [
                cell(local_datetime(obj.logged_at)),
                num_cell(obj.amount_ml, suffix="میلی‌لیتر", digits=0),
            ],
            "edit_url": reverse("tracking:water_update", args=[obj.pk]),
            "delete_url": reverse("tracking:water_delete", args=[obj.pk]),
        }


class WaterCreateView(SaveMessagesMixin, ContextTitlesMixin, OwnerQuerysetMixin, CreateView):
    model = WaterLog
    form_class = WaterEntryForm
    success_url = reverse_lazy("tracking:water_list")
    form_title = "💧 ثبت مصرف آب"
    list_url = "tracking:water_list"
    success_message = "مصرف آب ثبت شد. 💧"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class WaterUpdateView(ContextTitlesMixin, SaveMessagesMixin, OwnerQuerysetMixin, UpdateView):
    model = WaterLog
    form_class = WaterEntryForm
    success_url = reverse_lazy("tracking:water_list")
    form_title = "💧 ویرایش ثبت آب"
    list_url = "tracking:water_list"
    success_message = "ثبت آب ویرایش شد."


class WaterDeleteView(OwnerDeleteView):
    model = WaterLog
    list_url = "tracking:water_list"
    form_title = "حذف ثبت آب"
    delete_message = "ثبت آب حذف شد."


# ---------------------------------------------------------------------------
# مواد غذایی (کتابخانه اشتراکی — بدون user)
# ---------------------------------------------------------------------------
class IngredientListView(LoginRequiredMixin, TableListMixin, ListView):
    model = Ingredient
    table_title = "🥗 کتابخانه مواد غذایی"
    create_url_name = "tracking:ingredient_create"
    create_label = "+ ماده جدید"
    columns = [
        {"label": "نام"},
        {"label": "کالری/۱۰۰گرم"},
        {"label": "پروتئین"},
        {"label": "کربوهیدرات"},
        {"label": "چربی"},
    ]

    def row_builder(self, obj: Ingredient):
        is_staff = self.request.user.is_superuser
        return {
            "cells": [
                cell(obj.name),
                num_cell(obj.calories_per_100g, suffix="کیلوکالری"),
                num_cell(obj.protein_g, suffix="گرم"),
                num_cell(obj.carbs_g, suffix="گرم"),
                num_cell(obj.fat_g, suffix="گرم"),
            ],
            "edit_url": reverse("tracking:ingredient_update", args=[obj.pk]) if is_staff else None,
            "delete_url": reverse("tracking:ingredient_delete", args=[obj.pk]) if is_staff else None,
        }


class IngredientCreateView(
    SaveMessagesMixin, ContextTitlesMixin, LoginRequiredMixin, CreateView
):
    model = Ingredient
    form_class = IngredientForm
    success_url = reverse_lazy("tracking:ingredient_list")
    form_title = "🥗 ماده غذایی جدید"
    list_url = "tracking:ingredient_list"
    success_message = "ماده غذایی به کتابخانه اضافه شد."


class IngredientStaffMixin(LoginRequiredMixin, UserPassesTestMixin):
    """ویرایش/حذف کتابخانه مشترک فقط توسط مدیر مجاز است."""

    def test_func(self):
        return self.request.user.is_superuser


class IngredientUpdateView(ContextTitlesMixin, SaveMessagesMixin, IngredientStaffMixin, UpdateView):
    model = Ingredient
    form_class = IngredientForm
    success_url = reverse_lazy("tracking:ingredient_list")
    form_title = "🥗 ویرایش ماده غذایی"
    list_url = "tracking:ingredient_list"
    success_message = "ماده غذایی ویرایش شد."


class IngredientDeleteView(IngredientStaffMixin, DeleteView):
    model = Ingredient
    template_name = "tracking/object_delete.html"
    success_url = reverse_lazy("tracking:ingredient_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form_title"] = "حذف ماده غذایی"
        ctx["cancel_url"] = reverse_lazy("tracking:ingredient_list")
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "ماده غذایی حذف شد.")
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# غذا
# ---------------------------------------------------------------------------
class FoodListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = FoodLog
    table_title = "🍲 ثبت‌های غذا"
    create_url_name = "tracking:food_create"
    create_label = "+ غذای جدید"
    columns = [
        {"label": "زمان"},
        {"label": "وعده"},
        {"label": "عنوان"},
        {"label": "کالری کل"},
        {"label": "مواد"},
        {"label": "مکان"},
    ]

    def get_queryset(self):
        return super().get_queryset().prefetch_related("items__ingredient")

    @staticmethod
    def row_builder(obj: FoodLog):
        separator = ", " if is_english() else "، "
        ingredient_names = separator.join(item.ingredient.name for item in obj.items.all())
        return {
            "cells": [
                cell(local_datetime(obj.logged_at)),
                badge_cell(obj.get_meal_type_display(), "badge-food"),
                cell(obj.title),
                num_cell(float(obj.total_calories), suffix="کیلوکالری", digits=0),
                cell(ingredient_names or "—"),
                cell(obj.location or "—"),
            ],
            "edit_url": reverse("tracking:food_update", args=[obj.pk]),
            "delete_url": reverse("tracking:food_delete", args=[obj.pk]),
        }


class FoodEntryMixin(ContextTitlesMixin, OwnerQuerysetMixin):
    """پایه ساخت/ویرایش غذا با فرم‌ست مواد."""

    template_name = "tracking/food_form.html"
    list_url = "tracking:food_list"
    form_title = "🍲 غذای جدید"
    success_url = reverse_lazy("tracking:food_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.method == "POST":
            ctx["formset"] = FoodItemFormSet(self.request.POST, instance=self.object)
        else:
            ctx["formset"] = FoodItemFormSet(instance=self.object)
        return ctx


class FoodCreateView(SaveMessagesMixin, FoodEntryMixin, CreateView):
    model = FoodLog
    form_class = FoodEntryForm
    form_title = "🍲 غذای جدید"
    success_message = "غذا با موفقیت ثبت شد. 🍲"

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context["formset"]
        if not formset.is_valid():
            return self.render_to_response(context)
        with transaction.atomic():
            self.object = form.save(commit=False)
            self.object.user = self.request.user
            self.object.save()
            formset.instance = self.object
            formset.save()
        messages.success(self.request, self.success_message)
        return super_redirect_response(self)


class FoodUpdateView(SaveMessagesMixin, FoodEntryMixin, UpdateView):
    model = FoodLog
    form_class = FoodEntryForm
    form_title = "🍲 ویرایش غذا"
    success_message = "ثبت غذا ویرایش شد."

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context["formset"]
        if not formset.is_valid():
            return self.render_to_response(context)
        with transaction.atomic():
            self.object = form.save(commit=False)
            self.object.user = self.request.user
            self.object.save()
            formset.instance = self.object
            formset.save()
        messages.success(self.request, self.success_message)
        return super_redirect_response(self)


class FoodDeleteView(OwnerDeleteView):
    model = FoodLog
    list_url = "tracking:food_list"
    form_title = "حذف ثبت غذا"
    delete_message = "ثبت غذا حذف شد."


# ---------------------------------------------------------------------------
# ورزش
# ---------------------------------------------------------------------------
class ExerciseListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = ExerciseLog
    table_title = "🏃 ثبت‌های ورزش"
    create_url_name = "tracking:exercise_create"
    create_label = "+ ورزش جدید"
    columns = [
        {"label": "شروع"},
        {"label": "نوع"},
        {"label": "مدت"},
        {"label": "شدت"},
        {"label": "کالری"},
        {"label": "مکان"},
    ]

    def get_queryset(self):
        return super().get_queryset()

    @staticmethod
    def row_builder(obj: ExerciseLog):
        intensity_badge = {"low": "badge-water", "medium": "badge-food", "high": "badge-stress"}
        return {
            "cells": [
                cell(local_datetime(obj.start_time)),
                badge_cell(obj.get_exercise_type_display(), "badge-exercise"),
                num_cell(obj.duration_minutes, suffix="دقیقه", digits=0),
                badge_cell(obj.get_intensity_display(), intensity_badge.get(obj.intensity, "")),
                num_cell(obj.calories_burned, suffix="کیلوکالری", digits=0),
                cell(obj.location or "—"),
            ],
            "edit_url": reverse("tracking:exercise_update", args=[obj.pk]),
            "delete_url": reverse("tracking:exercise_delete", args=[obj.pk]),
        }


class ExerciseCreateView(SaveMessagesMixin, ContextTitlesMixin, OwnerQuerysetMixin, CreateView):
    model = ExerciseLog
    form_class = ExerciseEntryForm
    success_url = reverse_lazy("tracking:exercise_list")
    form_title = "🏃 ثبت تمرین ورزشی"
    list_url = "tracking:exercise_list"
    success_message = "تمرین شما ثبت شد. 💪"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class ExerciseUpdateView(ContextTitlesMixin, SaveMessagesMixin, OwnerQuerysetMixin, UpdateView):
    model = ExerciseLog
    form_class = ExerciseEntryForm
    success_url = reverse_lazy("tracking:exercise_list")
    form_title = "🏃 ویرایش ثبت ورزش"
    list_url = "tracking:exercise_list"
    success_message = "ثبت ورزش ویرایش شد."


class ExerciseDeleteView(OwnerDeleteView):
    model = ExerciseLog
    list_url = "tracking:exercise_list"
    form_title = "حذف ثبت ورزش"
    delete_message = "ثبت ورزش حذف شد."


# ---------------------------------------------------------------------------
# خواب
# ---------------------------------------------------------------------------
class SleepListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = SleepLog
    table_title = "🌙 ثبت‌های خواب"
    create_url_name = "tracking:sleep_create"
    create_label = "+ خواب جدید"
    columns = [
        {"label": "خوابیدن"},
        {"label": "بیداری"},
        {"label": "مدت"},
        {"label": "کیفیت"},
    ]

    @staticmethod
    def row_builder(obj: SleepLog):
        quality_badge = {1: "badge-stress", 2: "badge-stress", 3: "badge-food", 4: "badge-med", 5: "badge-med"}
        return {
            "cells": [
                cell(local_datetime(obj.bedtime)),
                cell(local_datetime(obj.wake_time)),
                num_cell(float(obj.sleep_duration_hours), suffix="ساعت"),
                badge_cell(obj.get_quality_display(), quality_badge.get(obj.quality, "")),
            ],
            "edit_url": reverse("tracking:sleep_update", args=[obj.pk]),
            "delete_url": reverse("tracking:sleep_delete", args=[obj.pk]),
        }


class SleepCreateView(SaveMessagesMixin, ContextTitlesMixin, OwnerQuerysetMixin, CreateView):
    model = SleepLog
    form_class = SleepEntryForm
    success_url = reverse_lazy("tracking:sleep_list")
    form_title = "🌙 ثبت خواب"
    list_url = "tracking:sleep_list"
    success_message = "ثبت خواب با موفقیت ذخیره شد. 🌙"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class SleepUpdateView(ContextTitlesMixin, SaveMessagesMixin, OwnerQuerysetMixin, UpdateView):
    model = SleepLog
    form_class = SleepEntryForm
    success_url = reverse_lazy("tracking:sleep_list")
    form_title = "🌙 ویرایش ثبت خواب"
    list_url = "tracking:sleep_list"
    success_message = "ثبت خواب ویرایش شد."


class SleepDeleteView(OwnerDeleteView):
    model = SleepLog
    list_url = "tracking:sleep_list"
    form_title = "حذف ثبت خواب"
    delete_message = "ثبت خواب حذف شد."


# ---------------------------------------------------------------------------
# دارو/مکمل
# ---------------------------------------------------------------------------
class SupplementListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = SupplementLog
    table_title = "💊 ثبت‌های دارو و مکمل"
    create_url_name = "tracking:supplement_create"
    create_label = "+ دارو/مکمل جدید"
    columns = [
        {"label": "نام"},
        {"label": "نوع"},
        {"label": "دوز"},
        {"label": "زمان‌بندی"},
        {"label": "وضعیت"},
        {"label": "مصرف واقعی"},
    ]

    @staticmethod
    def row_builder(obj: SupplementLog):
        status_badge = {"taken": "badge-med", "skipped": "badge-stress", "pending": "badge-food"}
        scheduled = local_digits(obj.scheduled_time.strftime("%H:%M")) if obj.scheduled_time else "—"
        return {
            "cells": [
                cell(obj.name),
                badge_cell(obj.get_kind_display(), "badge-med"),
                cell(f"{local_digits(obj.dosage)} {tr(obj.get_unit_display())}"),
                cell(scheduled),
                badge_cell(obj.get_status_display(), status_badge.get(obj.status, "")),
                cell(local_datetime(obj.taken_at) if obj.taken_at else "—"),
            ],
            "edit_url": reverse("tracking:supplement_update", args=[obj.pk]),
            "delete_url": reverse("tracking:supplement_delete", args=[obj.pk]),
        }


class SupplementCreateView(SaveMessagesMixin, ContextTitlesMixin, OwnerQuerysetMixin, CreateView):
    model = SupplementLog
    form_class = SupplementEntryForm
    success_url = reverse_lazy("tracking:supplement_list")
    form_title = "💊 ثبت دارو/مکمل"
    list_url = "tracking:supplement_list"
    success_message = "دارو/مکمل با موفقیت ثبت شد. 💊"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class SupplementUpdateView(ContextTitlesMixin, SaveMessagesMixin, OwnerQuerysetMixin, UpdateView):
    model = SupplementLog
    form_class = SupplementEntryForm
    success_url = reverse_lazy("tracking:supplement_list")
    form_title = "💊 ویرایش دارو/مکمل"
    list_url = "tracking:supplement_list"
    success_message = "ثبت دارو/مکمل ویرایش شد."


class SupplementDeleteView(OwnerDeleteView):
    model = SupplementLog
    list_url = "tracking:supplement_list"
    form_title = "حذف ثبت دارو/مکمل"
    delete_message = "ثبت دارو/مکمل حذف شد."


# ---------------------------------------------------------------------------
# استرس
# ---------------------------------------------------------------------------
class StressListView(OwnerQuerysetMixin, TableListMixin, ListView):
    model = StressLog
    table_title = "🧠 ثبت‌های استرس"
    create_url_name = "tracking:stress_create"
    create_label = "+ استرس جدید"
    columns = [
        {"label": "زمان"},
        {"label": "سطح"},
        {"label": "یادداشت"},
    ]

    @staticmethod
    def row_builder(obj: StressLog):
        color = "badge-med" if obj.level <= 3 else ("badge-food" if obj.level < 7 else "badge-stress")
        level_text = f"{local_digits(obj.level)} {tr('از ۱۰')}"
        return {
            "cells": [
                cell(local_datetime(obj.logged_at)),
                badge_cell(level_text, color),
                cell(obj.note or "—"),
            ],
            "edit_url": reverse("tracking:stress_update", args=[obj.pk]),
            "delete_url": reverse("tracking:stress_delete", args=[obj.pk]),
        }


class StressCreateView(SaveMessagesMixin, ContextTitlesMixin, OwnerQuerysetMixin, CreateView):
    model = StressLog
    form_class = StressEntryForm
    success_url = reverse_lazy("tracking:stress_list")
    form_title = "🧠 ثبت سطح استرس"
    list_url = "tracking:stress_list"
    success_message = "حالت امروز ثبت شد. یک نفس عمیق بکشید. 🌿"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class StressUpdateView(ContextTitlesMixin, SaveMessagesMixin, OwnerQuerysetMixin, UpdateView):
    model = StressLog
    form_class = StressEntryForm
    success_url = reverse_lazy("tracking:stress_list")
    form_title = "🧠 ویرایش ثبت استرس"
    list_url = "tracking:stress_list"
    success_message = "ثبت استرس ویرایش شد."


class StressDeleteView(OwnerDeleteView):
    model = StressLog
    list_url = "tracking:stress_list"
    form_title = "حذف ثبت استرس"
    delete_message = "ثبت استرس حذف شد."


def super_redirect_response(view):
    """ریدایرکت به success_url — مطابق رفتار پیش‌فرض فرم‌های مدل."""
    from django.http import HttpResponseRedirect

    return HttpResponseRedirect(view.get_success_url())
