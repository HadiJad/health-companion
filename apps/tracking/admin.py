"""ثبت همه مدل‌ها در پنل مدیریت با list_display و list_filter.

قاعدهٔ نمایش: هر تاریخ/ساعت قابل مشاهده در پنل به زبان فعال است (فارسی شمسی،
انگلیسی میلادی)؛ پایگاه داده میلادی می‌ماند و ستون‌ها با @admin.display مرتب می‌سازند.
"""

from django.contrib import admin

from apps.jalali_admin import JalaliModelAdmin
from apps.localization.dates import local_datetime
from apps.localization.formatting import local_digits

from apps.localization.dates import local_date

from .models import (
    ExerciseLog,
    FoodIngredient,
    FoodLog,
    Ingredient,
    MealPlan,
    MealPlanEntry,
    MealPlanFood,
    Profile,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)


@admin.register(Profile)
class ProfileAdmin(JalaliModelAdmin):
    list_display = (
        "user", "gender", "age", "height_cm", "location",
        "daily_water_goal_ml", "daily_calorie_goal", "birth_date_jalali",
    )
    list_filter = ("gender", "created_at")
    search_fields = ("user__username", "user__first_name", "user__last_name", "location")

    @admin.display(description="تاریخ تولد", ordering="birth_date")
    def birth_date_jalali(self, obj: Profile) -> str:
        return local_datetime(obj.birth_date) if obj.birth_date else "—"


@admin.register(WeightLog)
class WeightLogAdmin(JalaliModelAdmin):
    list_display = ("user", "weight_kg", "bmi", "measured_at_jalali")
    list_filter = ("measured_at",)
    search_fields = ("user__username",)

    @admin.display(description="زمان اندازه‌گیری", ordering="measured_at")
    def measured_at_jalali(self, obj: WeightLog) -> str:
        return local_datetime(obj.measured_at)


@admin.register(WaterLog)
class WaterLogAdmin(JalaliModelAdmin):
    list_display = ("user", "amount_ml", "logged_at_jalali")
    list_filter = ("logged_at",)
    search_fields = ("user__username",)

    @admin.display(description="زمان ثبت", ordering="logged_at")
    def logged_at_jalali(self, obj: WaterLog) -> str:
        return local_datetime(obj.logged_at)


@admin.register(Ingredient)
class IngredientAdmin(JalaliModelAdmin):
    list_display = ("name", "calories_per_100g", "protein_g", "carbs_g", "fat_g", "created_at_jalali")
    list_filter = ("created_at",)
    search_fields = ("name",)

    @admin.display(description="زمان ایجاد", ordering="created_at")
    def created_at_jalali(self, obj: Ingredient) -> str:
        return local_datetime(obj.created_at)


class FoodIngredientInline(admin.TabularInline):
    model = FoodIngredient
    extra = 1
    autocomplete_fields = ["ingredient"]


@admin.register(FoodLog)
class FoodLogAdmin(JalaliModelAdmin):
    list_display = ("user", "meal_type", "title", "total_calories", "logged_at_jalali")
    list_filter = ("meal_type", "logged_at")
    search_fields = ("user__username", "title")
    inlines = [FoodIngredientInline]

    @admin.display(description="زمان ثبت", ordering="logged_at")
    def logged_at_jalali(self, obj: FoodLog) -> str:
        return local_datetime(obj.logged_at)


@admin.register(ExerciseLog)
class ExerciseLogAdmin(JalaliModelAdmin):
    list_display = (
        "user", "exercise_type", "intensity", "duration_minutes",
        "calories_burned", "start_time_jalali",
    )
    list_filter = ("exercise_type", "intensity", "start_time")
    search_fields = ("user__username",)

    @admin.display(description="شروع", ordering="start_time")
    def start_time_jalali(self, obj: ExerciseLog) -> str:
        return local_datetime(obj.start_time)


@admin.register(SleepLog)
class SleepLogAdmin(JalaliModelAdmin):
    list_display = ("user", "bedtime_jalali", "wake_time_jalali", "sleep_duration_hours", "quality")
    list_filter = ("quality", "bedtime")
    search_fields = ("user__username",)

    @admin.display(description="خوابیدن", ordering="bedtime")
    def bedtime_jalali(self, obj: SleepLog) -> str:
        return local_datetime(obj.bedtime)

    @admin.display(description="بیداری", ordering="wake_time")
    def wake_time_jalali(self, obj: SleepLog) -> str:
        return local_datetime(obj.wake_time)


@admin.register(SupplementLog)
class SupplementLogAdmin(JalaliModelAdmin):
    list_display = ("user", "name", "kind", "dosage_display", "scheduled_time", "status", "taken_at_jalali")
    list_filter = ("kind", "status", "taken_at")
    search_fields = ("user__username", "name")

    @admin.display(description="دوز")
    def dosage_display(self, obj: SupplementLog) -> str:
        label = obj.get_unit_display()
        return f"{local_digits(obj.dosage)} {label}" if label else local_digits(obj.dosage)

    @admin.display(description="مصرف واقعی", ordering="taken_at")
    def taken_at_jalali(self, obj: SupplementLog) -> str:
        return local_datetime(obj.taken_at) if obj.taken_at else "—"


@admin.register(MealPlanFood)
class MealPlanFoodAdmin(JalaliModelAdmin):
    list_display = ("user", "meal_type", "name", "created_at_jalali")
    list_filter = ("meal_type", "created_at")
    search_fields = ("user__username", "name")

    @admin.display(description="زمان ایجاد", ordering="created_at")
    def created_at_jalali(self, obj: MealPlanFood) -> str:
        return local_datetime(obj.created_at)


@admin.register(MealPlan)
class MealPlanAdmin(JalaliModelAdmin):
    list_display = (
        "user", "title", "period_type", "start_date_jalali", "end_date_jalali", "day_count",
    )
    list_filter = ("period_type", "start_date")
    search_fields = ("user__username", "title")

    @admin.display(description="تاریخ شروع", ordering="start_date")
    def start_date_jalali(self, obj: MealPlan) -> str:
        return local_date(obj.start_date)

    @admin.display(description="تاریخ پایان", ordering="end_date")
    def end_date_jalali(self, obj: MealPlan) -> str:
        return local_date(obj.end_date)


@admin.register(MealPlanEntry)
class MealPlanEntryAdmin(JalaliModelAdmin):
    list_display = ("plan", "date_jalali", "meal_type", "food_name")
    list_filter = ("meal_type", "date")
    search_fields = ("food_name", "plan__user__username")

    @admin.display(description="تاریخ", ordering="date")
    def date_jalali(self, obj: MealPlanEntry) -> str:
        return local_date(obj.date)


@admin.register(StressLog)
class StressLogAdmin(JalaliModelAdmin):
    list_display = ("user", "level", "note", "logged_at_jalali")
    list_filter = ("level", "logged_at")
    search_fields = ("user__username", "note")

    @admin.display(description="زمان ثبت", ordering="logged_at")
    def logged_at_jalali(self, obj: StressLog) -> str:
        return local_datetime(obj.logged_at)
