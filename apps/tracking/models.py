"""
مدل‌های ردیابی سلامت (Health Companion).

قواعد:
- همه مدل‌های کاربرِ‌دار یک کلید خارجی به User دارند و همیشه از طریق
   query فیلتر شده با request.user خوانده می‌شوند.
- هر مدل created_at/updated_at دارد (TimestampedModel).
- سن، BMI، مدت‌ها و کالری‌ها هیچ‌وقت ذخیره نمی‌شوند؛ property محاسباتی‌اند.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.localization.dates import local_datetime
from apps.localization.formatting import local_digits
from apps.localization.translations import tr

# وزن پیش‌فرض برای محاسبه کالری وقتی هنوز کاربری وزنی ثبت نکرده است (کیلوگرم)
DEFAULT_BODY_WEIGHT_KG = Decimal("70.0")

# ضریب شدت فعالیت در محاسبه کالری (ضرب در کالری پایه)
INTENSITY_FACTOR = {
    "low": Decimal("0.8"),
    "medium": Decimal("1.0"),
    "high": Decimal("1.25"),
}


def round1(value: Decimal) -> Decimal:
    """گِرد کردن اعداد اعشاری به یک رقم اعشار."""
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


class TimeStampedModel(models.Model):
    """سری تایم‌استمپ مشترک همه مدل‌ها."""

    created_at = models.DateTimeField("زمان ایجاد", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین به‌روزرسانی", auto_now=True)

    class Meta:
        abstract = True


class Profile(TimeStampedModel):
    """پروفایل سلامت هر کاربر — سن هرگز ذخیره نمی‌شود و محاسباتی است."""

    class Gender(models.TextChoices):
        MALE = "male", "مرد"
        FEMALE = "female", "زن"
        OTHER = "other", "سایر"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="کاربر",
    )
    birth_date = models.DateField("تاریخ تولد", null=True, blank=True)
    height_cm = models.DecimalField(
        "قد (سانتی‌متر)", max_digits=5, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(50), MaxValueValidator(280)],
    )
    gender = models.CharField(
        "جنسیت", max_length=10, choices=Gender.choices, blank=True,
    )
    location = models.CharField("موقعیت (متن آزاد)", max_length=120, blank=True)
    daily_water_goal_ml = models.PositiveIntegerField(
        "هدف روزانه آب (میلی‌لیتر)", default=2000,
    )
    daily_calorie_goal = models.PositiveIntegerField(
        "هدف روزانه کالری", default=2000,
    )

    class Meta:
        verbose_name = "پروفایل کاربر"
        verbose_name_plural = "پروفایل‌های کاربران"
        ordering = ["user__username"]

    def __str__(self) -> str:
        return f"{tr('پروفایل')} {self.user.get_full_name() or self.user.username}"

    @property
    def age(self) -> int | None:
        """سن بر حسب سال — فقط محاسباتی و از birth_date."""
        if not self.birth_date:
            return None
        today = timezone.localdate()
        born = self.birth_date
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    @property
    def height_m(self) -> Decimal | None:
        """قد بر حسب متر (گرد کردن نیم‌بالا)."""
        if self.height_cm is None:
            return None
        return (self.height_cm / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP,
        )


class WeightLog(TimeStampedModel):
    """ثبت وزن بدن. BMI با property محاسبه می‌شود."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="weight_logs",
        verbose_name="کاربر",
    )
    weight_kg = models.DecimalField(
        "وزن (کیلوگرم)", max_digits=5, decimal_places=2,
        validators=[MinValueValidator(20), MaxValueValidator(400)],
    )
    measured_at = models.DateTimeField("زمان اندازه‌گیری", default=timezone.now)

    class Meta:
        verbose_name = "ثبت وزن"
        verbose_name_plural = "ثبت‌های وزن"
        ordering = ["-measured_at"]
        indexes = [models.Index(fields=["user", "measured_at"])]

    def __str__(self) -> str:
        return f"{tr('وزن')} {local_digits(self.weight_kg)} {tr('کیلوگرم')} — {local_datetime(self.measured_at)}"

    @property
    def bmi(self) -> Decimal | None:
        """شاخص توده بدنی = وزن (کیلوگرم) ÷ (قد (متر))² — بدون قد، None."""
        profile = getattr(self.user, "profile", None)
        height_m = profile.height_m if profile else None
        if not height_m:
            return None
        return round1(self.weight_kg / (height_m * height_m))


class WaterLog(TimeStampedModel):
    """مصرف آب. هدف روزانه از پروفایل کاربر خوانده می‌شود."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="water_logs",
        verbose_name="کاربر",
    )
    amount_ml = models.PositiveIntegerField(
        "مقدار (میلی‌لیتر)",
        validators=[MinValueValidator(1), MaxValueValidator(5000)],
    )
    logged_at = models.DateTimeField("زمان ثبت", default=timezone.now)

    class Meta:
        verbose_name = "ثبت آب"
        verbose_name_plural = "ثبت‌های آب"
        ordering = ["-logged_at"]
        indexes = [models.Index(fields=["user", "logged_at"])]

    def __str__(self) -> str:
        return f"{local_digits(self.amount_ml)} {tr('میلی‌لیتر')} {tr('آب')} — {local_digits(timezone.localtime(self.logged_at).strftime('%H:%M'))}"


class Ingredient(TimeStampedModel):
    """
    کتابخانه مواد غذایی (اشتراکی بین کاربران).
    مقدارها برای ۱۰۰ گرم ماده ثبت می‌شوند.
    """

    name = models.CharField("نام ماده", max_length=120, unique=True)
    calories_per_100g = models.DecimalField(
        "کالری در ۱۰۰ گرم", max_digits=6, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(2000)],
    )
    protein_g = models.DecimalField(
        "پروتئین (گرم)", max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )
    carbs_g = models.DecimalField(
        "کربوهیدرات (گرم)", max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )
    fat_g = models.DecimalField(
        "چربی (گرم)", max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "ماده غذایی"
        verbose_name_plural = "مواد غذایی"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class FoodIngredient(TimeStampedModel):
    """میان‌جای رابطه چند‌به‌چند غذا/ماده همراه با مقدار گرم."""

    food = models.ForeignKey(
        "tracking.FoodLog",
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="غذا",
    )
    ingredient = models.ForeignKey(
        "tracking.Ingredient",
        on_delete=models.PROTECT,
        related_name="food_items",
        verbose_name="ماده غذایی",
    )
    amount_grams = models.DecimalField(
        "مقدار (گرم)", max_digits=6, decimal_places=1,
        validators=[MinValueValidator(1), MaxValueValidator(5000)],
    )

    class Meta:
        verbose_name = "مقدار ماده در غذا"
        verbose_name_plural = "مقادیر مواد در غذاها"
        ordering = ["food", "ingredient__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["food", "ingredient"], name="unique_ingredient_per_food",
            ),
        ]

    def __str__(self) -> str:
        return f"{local_digits(self.amount_grams)} {tr('گرم')} {self.ingredient.name}"

    @property
    def calories(self) -> Decimal:
        """کالری این مقدار ماده = مقدار گرم ÷ ۱۰۰ × کالری ۱۰۰ گرم."""
        return (self.amount_grams / Decimal("100") * self.ingredient.calories_per_100g).quantize(
            Decimal("0.01")
        )


class FoodLog(TimeStampedModel):
    """ثبت وعده غذایی با ترکیب مواد."""

    class MealType(models.TextChoices):
        BREAKFAST = "breakfast", "صبحانه"
        LUNCH = "lunch", "ناهار"
        DINNER = "dinner", "شام"
        SNACK = "snack", "میان‌وعده"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_logs",
        verbose_name="کاربر",
    )
    meal_type = models.CharField("وعده", max_length=20, choices=MealType.choices)
    title = models.CharField("عنوان غذا", max_length=120)
    ingredients = models.ManyToManyField(
        "tracking.Ingredient",
        through="tracking.FoodIngredient",
        related_name="food_logs",
        verbose_name="مواد",
    )
    logged_at = models.DateTimeField("زمان ثبت", default=timezone.now)
    location = models.CharField("موقعیت (اختیاری)", max_length=120, blank=True)

    class Meta:
        verbose_name = "ثبت غذا"
        verbose_name_plural = "ثبت‌های غذا"
        ordering = ["-logged_at"]
        indexes = [models.Index(fields=["user", "logged_at"])]

    def __str__(self) -> str:
        return f"{self.title} ({tr(self.get_meal_type_display())})"

    @property
    def total_calories(self) -> Decimal:
        """کالری کل غذا = مجموع کالری همه مواد بر اساس مقدار گرم."""
        total = Decimal("0")
        for item in self.items.all():
            total += item.calories
        return round1(total)


class ExerciseLog(TimeStampedModel):
    """
    ثبت ورزش.

    فرمول تخمین کالری سوزانده‌شده:
        kcal_per_min = MET × 3.5 × وزن‌بدن(کیلوگرم) ÷ 200
        کالری = kcal_per_min × مدت(دقیقه) × ضریب شدت
    وزن بدن آخرین وزن ثبت‌شده کاربر است و در نبود آن ۷۰ کیلوگرم پیش‌فرض.
    """

    class ExerciseType(models.TextChoices):
        WALK = "walk", "پیاده‌روی"
        RUN = "run", "دوییدن"
        CYCLING = "cycling", "دوچرخه‌سواری"
        SWIMMING = "swimming", "شنا"
        GYM = "gym", "باشگاه/وزنه"
        YOGA = "yoga", "یوگا"
        OTHER = "other", "سایر"

    class Intensity(models.TextChoices):
        LOW = "low", "کم"
        MEDIUM = "medium", "متوسط"
        HIGH = "high", "زیاد"

    # مقدار MET برای هر نوع تمرین (Compendium of Physical Activities)
    MET_BY_TYPE = {
        "walk": Decimal("3.5"),
        "run": Decimal("9.8"),
        "cycling": Decimal("7.5"),
        "swimming": Decimal("8.0"),
        "gym": Decimal("6.0"),
        "yoga": Decimal("3.0"),
        "other": Decimal("5.0"),
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exercise_logs",
        verbose_name="کاربر",
    )
    exercise_type = models.CharField("نوع تمرین", max_length=20, choices=ExerciseType.choices)
    start_time = models.DateTimeField("شروع")
    end_time = models.DateTimeField("پایان")
    intensity = models.CharField("شدت", max_length=10, choices=Intensity.choices)
    location = models.CharField("موقعیت (اختیاری)", max_length=120, blank=True)

    class Meta:
        verbose_name = "ثبت ورزش"
        verbose_name_plural = "ثبت‌های ورزش"
        ordering = ["-start_time"]
        indexes = [models.Index(fields=["user", "start_time"])]

    def __str__(self) -> str:
        return f"{tr(self.get_exercise_type_display())} — {local_digits(self.duration_minutes)} {tr('دقیقه')}"

    @property
    def duration(self) -> timedelta:
        """مدت تمرین = فاصله زمانی پایان منهای شروع (حداقل صفر)."""
        delta = self.end_time - self.start_time
        return delta if delta > timedelta(0) else timedelta(0)

    @property
    def duration_minutes(self) -> int:
        """مدت تمرین بر حسب دقیقه گرد شده."""
        return round(self.duration.total_seconds() / 60)

    def _body_weight(self) -> Decimal:
        """آخرین وزن ثبت‌شده کاربر یا مقدار پیش‌فرض."""
        latest = self.user.weight_logs.order_by("-measured_at").first()
        return latest.weight_kg if latest else DEFAULT_BODY_WEIGHT_KG

    @property
    def calories_burned(self) -> int:
        """تخمین کالری سوزانده‌شده — طبق فرمول توضیح داده در docstring کلاس."""
        met = self.MET_BY_TYPE.get(self.exercise_type, Decimal("5.0"))
        factor = INTENSITY_FACTOR.get(self.intensity, Decimal("1.0"))
        kcal_per_min = met * Decimal("3.5") * self._body_weight() / Decimal("200")
        total = kcal_per_min * factor * Decimal(self.duration_minutes)
        return int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


class SleepLog(TimeStampedModel):
    """ثبت خواب. خوابیدن بعد نیمه‌شب پشتیبانی می‌شود."""

    class Quality(models.IntegerChoices):
        VERY_BAD = 1, "خیلی بد"
        BAD = 2, "بد"
        OK = 3, "متوسط"
        GOOD = 4, "خوب"
        EXCELLENT = 5, "عالی"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sleep_logs",
        verbose_name="کاربر",
    )
    bedtime = models.DateTimeField("ساعت خوابیدن")
    wake_time = models.DateTimeField("ساعت بیداری")
    quality = models.PositiveSmallIntegerField(
        "کیفیت", choices=Quality.choices, validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    class Meta:
        verbose_name = "ثبت خواب"
        verbose_name_plural = "ثبت‌های خواب"
        ordering = ["-bedtime"]
        indexes = [models.Index(fields=["user", "bedtime"])]

    def __str__(self) -> str:
        return f"{tr('خواب')} {local_digits(self.sleep_duration_hours)} {tr('ساعت')} — {tr('کیفیت')} {local_digits(self.quality)}"

    @property
    def sleep_duration(self) -> timedelta:
        """
        مدت خواب = بیداری منهای خوابیدن.
        اگر بیداری قبل از خوابیدن باشد یعنی بعد نیمه‌شب بوده و یک روز اضافه می‌شود.
        """
        delta = self.wake_time - self.bedtime
        if delta <= timedelta(0):
            delta = delta + timedelta(days=1)
        return delta

    @property
    def sleep_duration_hours(self) -> Decimal:
        """مدت خواب بر حسب ساعت با یک رقم اعشار."""
        hours = Decimal(str(self.sleep_duration.total_seconds())) / Decimal("3600")
        return round1(hours)


class SupplementLog(TimeStampedModel):
    """ثبت داروها/ویتامین‌ها به‌صورت روزانه با وضعیت مصرف."""

    class Kind(models.TextChoices):
        MEDICATION = "medication", "دارو"
        VITAMIN = "vitamin", "ویتامین/مکمل"

    class Unit(models.TextChoices):
        MG = "mg", "میلی‌گرم"
        MCG = "mcg", "میکروگرم"
        ML = "ml", "میلی‌لیتر"
        TABLET = "tablet", "قرص"
        CAPSULE = "capsule", "کپسول"
        SPOON = "spoon", "قاشق/برش"

    class Status(models.TextChoices):
        TAKEN = "taken", "مصرف شد"
        SKIPPED = "skipped", "صرف نظر شد"
        PENDING = "pending", "در انتظار"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="supplement_logs",
        verbose_name="کاربر",
    )
    kind = models.CharField("نوع", max_length=20, choices=Kind.choices)
    name = models.CharField("نام", max_length=120)
    dosage = models.CharField("دوز", max_length=50)
    unit = models.CharField("واحد", max_length=10, choices=Unit.choices)
    scheduled_time = models.TimeField("زمان‌بندی مصرف", null=True, blank=True)
    status = models.CharField("وضعیت", max_length=10, choices=Status.choices, default=Status.PENDING)
    taken_at = models.DateTimeField("زمان مصرف واقعی", null=True, blank=True)

    class Meta:
        verbose_name = "ثبت دارو/مکمل"
        verbose_name_plural = "ثبت‌های دارو/مکمل"
        ordering = ["-taken_at", "-created_at"]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self) -> str:
        return f"{self.name} ({tr(self.get_status_display())})"

    @property
    def is_taken(self) -> bool:
        return self.status == self.Status.TAKEN

    @property
    def day(self) -> date:
        """روز متعلق به این ثبت — از زمان مصرف واقعی، در نبودش زمان ایجاد."""
        reference = self.taken_at or self.created_at
        return timezone.localdate(reference)


class MealPlanFood(TimeStampedModel):
    """
    غذای دلخواه کاربر برای استفاده در برنامهٔ غذایی، به تفکیک وعده.

    کاربر برای هر وعده (صبحانه/ناهار/شام) فهرستی از غذاها ثبت می‌کند و
    سرویس برنامه‌ریزی از همین فهرست‌ها جدول هفتگی/ماهانه/فصلی می‌سازد.
    """

    class MealType(models.TextChoices):
        BREAKFAST = "breakfast", "صبحانه"
        LUNCH = "lunch", "ناهار"
        DINNER = "dinner", "شام"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="meal_plan_foods",
        verbose_name="کاربر",
    )
    meal_type = models.CharField("وعده", max_length=20, choices=MealType.choices)
    name = models.CharField("نام غذا", max_length=120)

    class Meta:
        verbose_name = "غذای برنامه غذایی"
        verbose_name_plural = "غذاهای برنامه غذایی"
        ordering = ["meal_type", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "meal_type", "name"],
                name="unique_meal_plan_food_per_user_meal",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({tr(self.get_meal_type_display())})"


class MealPlan(TimeStampedModel):
    """یک برنامهٔ غذایی برای بازه‌ای از روزها (هفته، ماه شمسی، فصل یا بازه دلخواه)."""

    class PeriodType(models.TextChoices):
        WEEK = "week", "هفتگی"
        MONTH = "month", "ماهانه"
        SEASON = "season", "فصلی"
        CUSTOM = "custom", "بازه دلخواه"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="meal_plans",
        verbose_name="کاربر",
    )
    title = models.CharField("عنوان", max_length=120)
    period_type = models.CharField(
        "نوع برنامه", max_length=10, choices=PeriodType.choices, default=PeriodType.WEEK,
    )
    start_date = models.DateField("تاریخ شروع")
    end_date = models.DateField("تاریخ پایان")

    class Meta:
        verbose_name = "برنامه غذایی"
        verbose_name_plural = "برنامه‌های غذایی"
        ordering = ["-start_date", "-created_at"]
        indexes = [models.Index(fields=["user", "start_date"])]

    def __str__(self) -> str:
        return f"{tr(self.title)} — {tr(self.get_period_type_display())}"

    @property
    def day_count(self) -> int:
        """تعداد روزهای برنامه (با احتساب روز شروع و پایان)."""
        return (self.end_date - self.start_date).days + 1


class MealPlanEntry(TimeStampedModel):
    """یک وعده در یک روز مشخص از برنامهٔ غذایی (نام غذا به‌صورت snapshot هم نگه داشته می‌شود)."""

    plan = models.ForeignKey(
        MealPlan,
        on_delete=models.CASCADE,
        related_name="entries",
        verbose_name="برنامه غذایی",
    )
    date = models.DateField("تاریخ")
    meal_type = models.CharField("وعده", max_length=20, choices=MealPlanFood.MealType.choices)
    food = models.ForeignKey(
        MealPlanFood,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="entries",
        verbose_name="غذا",
    )
    food_name = models.CharField("نام غذا", max_length=120)

    class Meta:
        verbose_name = "وعده برنامه غذایی"
        verbose_name_plural = "وعده‌های برنامه غذایی"
        ordering = ["date", "meal_type"]
        constraints = [
            models.UniqueConstraint(
                fields=["plan", "date", "meal_type"],
                name="unique_meal_plan_entry_per_plan_day_meal",
            ),
        ]
        indexes = [models.Index(fields=["plan", "date"])]

    def __str__(self) -> str:
        return f"{self.food_name} ({tr(self.get_meal_type_display())})"

    @property
    def display_name(self) -> str:
        """نام به‌روز غذا اگر هنوز در فهرست باشد؛ در غیر این صورت نام ذخیره‌شده."""
        if self.food_id and self.food:
            return self.food.name
        return self.food_name


class StressLog(TimeStampedModel):
    """ثبت میزان استرس روزانه از ۱ تا ۱۰."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="stress_logs",
        verbose_name="کاربر",
    )
    level = models.PositiveSmallIntegerField(
        "سطح استرس", validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    note = models.TextField("یادداشت", blank=True)
    logged_at = models.DateTimeField("زمان ثبت", default=timezone.now)

    class Meta:
        verbose_name = "ثبت استرس"
        verbose_name_plural = "ثبت‌های استرس"
        ordering = ["-logged_at"]
        indexes = [models.Index(fields=["user", "logged_at"])]

    def __str__(self) -> str:
        return f"{tr('استرس')} {tr('سطح')} {local_digits(self.level)} — {local_datetime(self.logged_at)}"
