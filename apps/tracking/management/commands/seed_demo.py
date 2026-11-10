"""
ساخت داده‌های نمایشی (دمو) ۳۰ روزه برای کاربر دمو تا نمودارها از ابتدا پُر باشند.

مثال:
    python manage.py seed_demo                 # کاربر demo / گذرواژه demo1234
    python manage.py seed_demo --fresh         # پاک‌سازی و بازسازی کامل
"""
import random
from datetime import date, datetime, time as dtime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.tracking.models import (
    ExerciseLog,
    FoodIngredient,
    FoodLog,
    Ingredient,
    Profile,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)

User = get_user_model()

# (نام، کالری ۱۰۰گرم، پروتئین، کربوهیدرات، چربی)
INGREDIENTS = [
    ("برنج سفید پخته", 130, 2.7, 28.2, 0.3),
    ("مرغ گریل", 165, 31.0, 0.0, 3.6),
    ("تخم‌مرغ سوخته", 155, 13.0, 1.1, 11.0),
    ("نان سنگک", 250, 9.0, 48.0, 2.0),
    ("پنیر کم‌نمک", 300, 22.0, 2.0, 23.0),
    ("سیب", 52, 0.3, 13.8, 0.2),
    ("ماست کم‌چرب", 56, 5.0, 5.5, 3.0),
    ("عسل طبیعی", 304, 0.3, 82.0, 0.0),
    ("گردو", 654, 15.2, 13.7, 65.2),
    ("هویج", 41, 0.9, 9.6, 0.2),
    ("ماکارونی پخته", 158, 5.8, 30.9, 0.9),
    ("گوجه فرنگی", 18, 0.9, 3.9, 0.2),
    ("خیار", 15, 0.7, 3.6, 0.1),
    ("شیر کم‌چرب", 61, 3.2, 4.8, 3.3),
    ("خرما", 282, 2.5, 75.0, 0.4),
    ("عدس پخته", 116, 9.0, 20.1, 0.4),
    ("سبزی بخارپز", 35, 2.5, 7.0, 0.4),
    ("گوشت قرمز گریل", 250, 26.0, 0.0, 17.0),
    ("بادام", 579, 21.0, 21.6, 50.0),
    ("کاهو", 15, 1.4, 2.9, 0.2),
    ("روغن زیتون", 884, 0.0, 0.0, 100.0),
    ("پنیر لیقوان", 350, 25.0, 1.5, 27.0),
]

# (عنوان، {نام ماده: گرم})
BREAKFASTS = [
    ("املت اسفناج با نان سنگک", {"تخم‌مرغ سوخته": 100, "نان سنگک": 80, "سبزی بخارپز": 60, "روغن زیتون": 8}),
    ("نان و پنیر و گردو", {"نان سنگک": 90, "پنیر کم‌نمک": 60, "گردو": 20}),
    ("صبحانه سبک با ماست", {"ماست کم‌چرب": 200, "خرما": 35, "بادام": 20}),
    ("نان و پنیر لیقوان", {"نان سنگک": 85, "پنیر لیقوان": 55, "هویج": 50}),
]

LUNCHES = [
    ("برنج با مرغ گریل و سالاد", {"برنج سفید پخته": 200, "مرغ گریل": 150, "گوجه فرنگی": 60, "خیار": 60}),
    ("عدس پلو ساده", {"برنج سفید پخته": 180, "عدس پخته": 150, "کاهو": 40}),
    ("ماکارونی با گوشت", {"ماکارونی پخته": 230, "گوشت قرمز گریل": 110, "گوجه فرنگی": 70}),
    ("چلو مِرغ گریل", {"برنج سفید پخته": 170, "مرغ گریل": 130, "خیار": 50, "گوجه فرنگی": 40}),
]

DINNERS = [
    ("سوپ سبزی با نان و پنیر", {"سبزی بخارپز": 200, "نان سنگک": 60, "پنیر کم‌نمک": 40}),
    ("سالاد کاهو با مرغ", {"کاهو": 90, "مرغ گریل": 110, "گوجه فرنگی": 50, "روغن زیتون": 6}),
    ("حلوا سیب با بادام", {"سیب": 150, "ماست کم‌چرب": 130, "بادام": 22}),
    ("نان و پنیر و سبزی", {"نان سنگک": 70, "پنیر لیقوان": 45, "سبزی بخارپز": 80}),
]

SNACKS = [
    ("میان‌وعده سیب و گردو", {"سیب": 130, "گردو": 20}),
    ("شیر و خرما", {"شیر کم‌چرب": 200, "خرما": 35}),
    ("هویج و بادام", {"هویج": 90, "بادام": 18}),
    ("عسل با نان", {"نان سنگک": 45, "عسل طبیعی": 12}),
]

EXERCISE_DAYS_TYPES = ["walk", "gym", "run", "cycling", "yoga", "swimming"]
STRESS_NOTES = [
    "",
    "پروژه کاری شلوغ بود.",
    "ورزش خوب دلم را باز کرد.",
    "کمی سردرد داشتم.",
    "خواب عمقی و آرامش خوب.",
    "کمی نگرانی درباره امروز.",
]


class Command(BaseCommand):
    help = "ساخت ۳۰ روز داده‌های واقع‌گرایانه برای کاربر دمو (نمودارها از ابتدا پُر باشند)"

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo", help="نام کاربری دمو (پیش‌فرض: demo)")
        parser.add_argument("--password", default="demo1234", help="گذرواژه دمو (پیش‌فرض: demo1234)")
        parser.add_argument("--fresh", action="store_true", help="حذف ثبت‌های قبلی و ساخت مجدد")

    # ---------------- ابزار کمکی ----------------
    @staticmethod
    def _aware(day: object, hour: int, minute: int = 0):
        base = datetime.combine(day, dtime(hour, minute))
        return timezone.make_aware(base)

    def handle(self, *args, **options):
        username = options["username"]
        password = options["password"]
        fresh = options["fresh"]

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "first_name": "کاربر",
                "last_name": "نمونه",
                "email": f"{username}@example.local",
            },
        )
        if created or not user.check_password(password):
            user.set_password(password)
            user.save()

        profile, _ = Profile.objects.get_or_create(user=user)
        profile.birth_date = profile.birth_date or date(1994, 3, 25)
        profile.height_cm = profile.height_cm or 175
        profile.gender = profile.gender or "other"
        profile.location = profile.location or "تهران"
        profile.daily_water_goal_ml = 2200
        profile.daily_calorie_goal = 2200
        profile.save()
        self.stdout.write(
            f"پروفایل دمو: قد {profile.height_cm}cm، هدف آب {profile.daily_water_goal_ml}ml، هدف کالری {profile.daily_calorie_goal}"
        )

        if not fresh and (user.weight_logs.exists() or user.water_logs.exists()):
            self.stdout.write(self.style.WARNING(
                f"ثبت‌هایی برای «{username}» از قبل وجود دارد؛ چیزی تغییر نکرد. (برای بازسازی از --fresh استفاده کنید)"
            ))
            return
        if fresh:
            for model in (WeightLog, WaterLog, FoodLog, ExerciseLog, SleepLog, SupplementLog, StressLog):
                model.objects.filter(user=user).delete()
            self.stdout.write("ثبت‌های قبلی کاربر دمو پاک شد.")

        random.seed(1024)  # مطمئن بازتولید = قابل بازسازی
        now_local = timezone.localtime()
        today = now_local.date()

        ingredients = {}
        for name, kcal, protein, carbs, fat in INGREDIENTS:
            obj, _ = Ingredient.objects.get_or_create(
                name=name,
                defaults={
                    "calories_per_100g": kcal,
                    "protein_g": protein,
                    "carbs_g": carbs,
                    "fat_g": fat,
                },
            )
            ingredients[name] = obj

        weight_logs, water_logs, food_logs, food_items = [], [], [], []
        exercise_logs, sleep_logs, supplement_logs, stress_logs = [], [], [], []

        base_weight = 84.5

        for day_index in range(30):
            day = today - timedelta(days=29 - day_index)
            weight = base_weight - 0.065 * day_index + random.uniform(-0.25, 0.25)  # روند نزولی ملایم
            is_today = day == today

            # ---- وزن (هر ۲-۳ روز) ----
            if day_index % 3 == 0:
                measured = self._aware(day, 7, 30)
                if is_today and measured > now_local:
                    measured = now_local - timedelta(minutes=20)
                weight_logs.append(WeightLog(user=user, weight_kg=round(weight, 2), measured_at=measured))

            # ---- آب (۲ تا ۴ بار در روز) ----
            water_slots = [8, 11, 14, 17, 20]
            for slot in random.sample(water_slots, k=random.choice([2, 3, 4])):
                logged = self._aware(day, slot, random.choice([0, 15, 30, 45]))
                if is_today and logged > now_local:
                    continue
                water_logs.append(WaterLog(user=user, amount_ml=random.choice([250, 350, 500, 600]), logged_at=logged))

            # ---- غذا ----
            meal_slots = {
                "breakfast": (8, random.randint(0, 3) * 10),
                "lunch": (13, random.choice([0, 20, 40])),
                "dinner": (20, random.choice([0, 30])),
            }
            skipable = random.random() < 0.06  # گاهی شام ثبت نمی‌شود
            for idx, (meal, title_map) in enumerate(
                (
                    ("breakfast", random.choice(BREAKFASTS)),
                    ("lunch", random.choice(LUNCHES)),
                    ("dinner", None if skipable else random.choice(DINNERS)),
                )
            ):
                if title_map is None:
                    continue
                title, components = title_map
                hour, minute = meal_slots[meal]
                logged = self._aware(day, hour, minute)
                if is_today and logged > now_local:
                    continue
                food = FoodLog(
                    user=user,
                    meal_type=meal,
                    title=title,
                    logged_at=logged + timedelta(minutes=random.randint(0, 10)),
                    location=random.choice(["", "خانه", "", "دفتر", ""]),
                )
                food_logs.append((food, components))

            # میان‌وعده (۲ روز در میان)
            if day_index % 2 == 1:
                snack = random.choice(SNACKS)
                logged = self._aware(day, 16, random.choice([30, 45]))
                if not (is_today and logged > now_local):
                    food_logs.append(
                        (FoodLog(user=user, meal_type="snack", title=snack[0], logged_at=logged, location=""),
                         snack[1])
                    )

            # ---- ورزش (~۲-۳ بار در هفته؛ حداقل ۴-۵ بار در ۳۰ روز) ----
            if random.random() < 0.45:
                etype = random.choice(EXERCISE_DAYS_TYPES)
                minutes = random.choice([25, 35, 45, 60, 75])
                intensity = "medium"
                if minutes >= 60:
                    intensity = "high"
                elif etype == "yoga" and minutes < 40:
                    intensity = "low"
                start = self._aware(day, random.randint(18, 21), random.choice([0, 15, 30]))
                end = start + timedelta(minutes=minutes)
                if is_today and end > now_local:
                    continue
                exercise_logs.append(
                    ExerciseLog(
                        user=user,
                        exercise_type=etype,
                        start_time=start,
                        end_time=end,
                        intensity=intensity,
                        location=random.choice(["", "خانه", "", "پارک", "باشگاه"]),
                    )
                )

            # ---- خواب (خوابِ شب؛ برای امروز ثبت نمی‌شود) ----
            if not is_today:
                bedtime = self._aware(day, random.choice([22, 23, 0, 1]), random.choice([0, 15, 30, 45]))
                if bedtime.hour in (0, 1):
                    bed_day = day + timedelta(days=1) if bedtime.hour in (0, 1) else day
                    bedtime = self._aware(bed_day, bedtime.hour, bedtime.minute)
                wake = bedtime + timedelta(hours=random.randint(6, 8), minutes=random.choice([0, 15, 30, 45]))
                quality = random.choices([1, 2, 3, 4, 5], weights=[3, 7, 20, 45, 25])[0]
                sleep_logs.append(SleepLog(user=user, bedtime=bedtime, wake_time=wake, quality=quality))

            # ---- دارو/مکمل ----
            for name, kind, dosage, unit, schedule_h in (
                ("قرص ویتامین D", "vitamin", "1000", "mcg", 8),
                ("قرص آهن", "medication", "325", "mg", 14),
                ("امگا ۳", "vitamin", "1000", "mg", 20),
            ):
                scheduled = dtime(schedule_h, 0)
                if is_today:
                    if scheduled > now_local.time():
                        supplement_logs.append(
                            SupplementLog(user=user, kind=kind, name=name, dosage=dosage, unit=unit,
                                          scheduled_time=scheduled, status="pending", taken_at=None)
                        )
                        continue
                status = "taken" if random.random() < 0.85 else "skipped"
                taken_at = self._aware(day, schedule_h, random.choice([0, 10, 25]))
                if is_today and taken_at > now_local:
                    continue
                supplement_logs.append(
                    SupplementLog(user=user, kind=kind, name=name, dosage=dosage, unit=unit,
                                  scheduled_time=scheduled, status=status, taken_at=taken_at)
                )

            # ---- استرس ----
            level = random.choices([1, 2, 3, 4, 5, 6, 7, 8, 9], weights=[8, 12, 20, 22, 16, 10, 7, 4, 1])[0]
            logged = self._aware(day, 21, 30)
            if is_today and logged > now_local:
                continue
            stress_logs.append(
                StressLog(user=user, level=level, note=random.choice(STRESS_NOTES), logged_at=logged)
            )

        # ---- ذخیره گروهی ----
        WeightLog.objects.bulk_create(weight_logs)
        WaterLog.objects.bulk_create(water_logs)
        ExerciseLog.objects.bulk_create(exercise_logs)
        SleepLog.objects.bulk_create(sleep_logs)
        SupplementLog.objects.bulk_create(supplement_logs)
        StressLog.objects.bulk_create(stress_logs)

        fresh_logs = FoodLog.objects.bulk_create([f for f, _ in food_logs])
        items = []
        for food_log, components in zip(fresh_logs, [c for _, c in food_logs]):
            for name, grams in components.items():
                items.append(
                    FoodIngredient(food=food_log, ingredient=ingredients[name], amount_grams=grams)
                )
        FoodIngredient.objects.bulk_create(items)

        self.stdout.write(self.style.SUCCESS(
            f"✅ ۳۰ روز داده برای «{username}» ساخته شد.\n"
            f"   ورود: نام کاربری {username} و گذرواژه {password}\n"
            f"   (وزن {len(weight_logs)} | آب {len(water_logs)} | غذا {len(food_logs)} | "
            f"ورزش {len(exercise_logs)} | خواب {len(sleep_logs)} | دارو {len(supplement_logs)} | استرس {len(stress_logs)})"
        ))
