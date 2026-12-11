# مستندات کامل سلامت یار (فارسی)

> این سند مرجع کامل پروژه است: نصب، اجرا، ساختار کد، هر ماژول، سیستم دو‌زبانه،
> تاریخ شمسی/میلادی، آفلاین بودن، تست‌ها و نگهداری. برای نسخهٔ انگلیسی:
> [`docs/en.md`](en.md).

---

## ۱) سلامت یار چیست؟

سلامت یار یک وب‌اپلیکیشن **کاملاً آفلاین** برای ثبت و پیگیری روزانهٔ سلامت شخصی است.
هفت حوزهٔ ثبت دارد: وزن، آب، غذا، ورزش، خواب، دارو/مکمل و استرس؛ به‌همراه
داشبورد نموداری، «نمرهٔ سلامت» روزانه و گزارش‌های فیلترشدنی با خروجی CSV.

ویژگی‌های کلیدی:

- **دو‌زبانه**: فارسی (راست‌به‌چپ، تقویم شمسی) و انگلیسی (چپ‌به‌راست، تقویم میلادی).
- **انتخاب‌گر تاریخ/ساعت** با تقویم ماه و صفحهٔ ساعتِ عقربه‌ای (سبک HandyControl)،
  هماهنگ با تم روشن/تیره و با ارقام فارسی در حالت فارسی.
- **ساعت و تاریخ زنده** در سربرگ همهٔ صفحات.
- **بدون ثبت‌نام عمومی**: حساب‌ها فقط توسط مدیر ساخته می‌شوند.
- **بدون اینترنت**: همهٔ کتابخانه‌ها و فونت‌ها محلی‌اند؛ نصب هم از پوشهٔ `wheels/` انجام می‌شود.
- **PWA**: نصب روی موبایل/دسکتاپ و باز شدن حتی بدون شبکه پس از اولین بازدید.

---

## ۲) پیش‌نیازها

| مورد | حداقل | توضیح |
|---|---|---|
| پایتون | ۳٫۱۱ (تست‌شده روی ۳٫۱۴) | `python3 --version` |
| ماژول venv | — | در Debian/Ubuntu: `sudo apt install python3-venv` |
| سیستم‌عامل | لینوکس/مک | اسکریپت‌ها bash هستند |
| اینترنت | **لازم نیست** | همهٔ بسته‌ها در `wheels/` هستند |

---

## ۳) نصب، اجرا و توقف

### ۳٫۱ نصب (کاملاً آفلاین)

```bash
cd /مسیر/پروژه/health-companion
bash install.sh
```

`install.sh` این کارها را انجام می‌دهد:

1. بررسی نسخهٔ پایتون و وجود `venv`.
2. ساخت `.venv` (اگر نباشد) و نصب بسته‌های پایتون از `wheels/` با
   `pip install --no-index --find-links=wheels -r requirements.txt`.
3. ساخت `.env` از `.env.example`، تولید یک `DJANGO_SECRET_KEY` تصادفی و
   تضمین `DJANGO_ALLOWED_HOSTS=*` تا خطای `Bad Request (400)` روی شبکهٔ محلی
   یا VPS رخ ندهد.
4. اجرای `migrate` و `collectstatic` (استاتیک‌ها محلی‌اند).
5. ساخت حساب مدیر پیش‌فرض `admin` با گذرواژهٔ `admin+123`.
6. قابل‌اجرا کردن `start.sh` / `stop.sh` / `restart.sh` / `uninstall.sh`.

در پایان نصب، آدرس محلی، آی‌پی شبکه/VPS، پورت و نام کاربری/گذرواژهٔ مدیر
به‌صورت خلاصه نمایش داده می‌شود.

شخصی‌سازی حساب مدیر با متغیر محیطی:

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD='admin+123' bash install.sh
```

> **نکتهٔ امنیتی**: پس از اولین ورود، گذرواژهٔ `admin` را از مسیر
> «پروفایل → تغییر گذرواژه» یا فرمان زیر عوض کنید:
>
> ```bash
> .venv/bin/python manage.py changepassword admin
> ```

### ۳٫۲ اجرا / توقف / اجرای مجدد

```bash
./start.sh      # اجرای gunicorn در پس‌زمینه + ساخت run/gunicorn.pid
./stop.sh       # توقف آرام (SIGTERM) و سپس SIGKILL در صورت نیاز
./restart.sh    # stop + collectstatic + start
```

- `restart.sh` پیش از اجرا، استاتیک‌ها را با `collectstatic --noinput` تازه می‌کند
  تا فایل‌های CSS/JS جدید (مثل `datetime-picker.css`) بدون خطای ۵۰۰ بارگذاری شوند.

- `stop.sh` (و در نتیجه `restart.sh`) **نمونه‌های قدیمی/جاماندهٔ gunicorn** را هم
  متوقف می‌کند؛ مثلاً نسخهٔ قبلی که پس از تغییر نام یا جابه‌جایی پوشهٔ پروژه روی
  `APP_PORT` باقی مانده است. در غیر این صورت نمونهٔ جدید نمی‌تواند به پورت وصل
  شود و نمونهٔ قدیمی همچنان خطای `Server Error (500)` نشان می‌دهد. `start.sh`
  اکنون پاسخ HTTP را بررسی می‌کند و به‌جای چاپ `[ok]` نادرست، خطا می‌دهد.

- اگر پورت در اختیار برنامهٔ دیگری باشد، اسکریپت‌ها آن را نمی‌کشند و با پیام
  واضح متوقف می‌شوند؛ `APP_PORT` را در `.env` عوض کنید یا پورت را آزاد کنید.

- آدرس پیش‌فرض: `http://127.0.0.1:8001/` (روی `0.0.0.0:8001` گوش می‌دهد).
- پس از اجرا، `start.sh` آی‌پی شبکه/VPS، پورت و اطلاعات ورود مدیر را چاپ می‌کند.
- PID: `run/gunicorn.pid` — لاگ‌ها: `logs/access.log` و `logs/error.log`.
- تنظیم پورت/میزبان/workerها در `.env`:

```ini
APP_HOST=0.0.0.0
APP_PORT=8001
GUNICORN_WORKERS=3
GUNICORN_TIMEOUT=120
```

### ۳٫۳ اجرای توسعه (اختیاری)

```bash
source .venv/bin/activate
python manage.py migrate
python manage.py seed_demo       # ۳۰ روز داده نمونه برای کاربر demo/demo1234
python manage.py runserver
```

### ۳٫۴ نصب به‌عنوان سرویس systemd (اختیاری)

```bash
sudo bash deployment/install_systemd.sh
systemctl status health-companion.service
journalctl -u health-companion.service -f
```

### ۳٫۵ حذف کامل پروژه

```bash
bash uninstall.sh              # با پرسش تأیید
bash uninstall.sh --keep-data  # پشتیبان‌گیری از db.sqlite3، media/ و .env و سپس حذف
bash uninstall.sh --yes        # بدون پرسش تأیید (برای اسکریپت/اتوماسیون)
```

`uninstall.sh` سرویس gunicorn را متوقف می‌کند، سرویس systemd را (در صورت
دسترسی کافی) غیرفعال و حذف می‌کند، در صورت درخواست از داده‌ها در پوشهٔ خانه
پشتیبان می‌گیرد و سپس کل پوشهٔ پروژه — شامل `.venv`، دیتابیس، مدیا، لاگ‌ها،
فایل‌های استاتیک و کد — را پاک می‌کند. بدون `--keep-data` همهٔ داده‌ها برای
همیشه حذف می‌شوند.

### ۳٫۶ اجرا روی شبکهٔ محلی (LAN) و سرور VPS

این پروژه برای اجرا روی `0.0.0.0` آماده است؛ فقط باید پورت در فایروال باز باشد:

```bash
bash install.sh
./start.sh

# اگر فایروال فعال است (Ubuntu/Debian):
sudo ufw allow 8001/tcp
```

سپس از هر دستگاه دیگر در شبکه:

```
http://<LAN-IP>:8001/
```

و روی VPS:

```
http://<SERVER-PUBLIC-IP>:8001/
```

`install.sh` و `start.sh` آی‌پی محلی و عمومی را خودکار تشخیص می‌دهند و همراه با
پورت، کاربر `admin` و گذرواژهٔ `admin+123` نمایش می‌دهند.

**رفع خطای `Bad Request (400)`**: این خطا زمانی رخ می‌دهد که دامنه/آی‌پی
درخواست در `DJANGO_ALLOWED_HOSTS` نباشد. مقدار پیش‌فرض `*` است و باید در `.env`
همان مقدار بماند:

```bash
grep '^DJANGO_ALLOWED_HOSTS=' .env
# خروجی مورد انتظار: DJANGO_ALLOWED_HOSTS=*
./restart.sh
```

برای امنیت بیشتر می‌توانید `*` را با فهرست دقیق دامنه/آی‌پی جایگزین کنید؛
آی‌پی‌های محلی سرور به‌صورت خودکار به فهرست اضافه می‌شوند. در حالت systemd هم
`deployment/install_systemd.sh` مقدار `DJANGO_ALLOWED_HOSTS` را از `.env` به
سرویس منتقل می‌کند.

### ۳٫۷ به‌روزرسانی نسخهٔ نصب‌شده

برای اعمال تغییرات جدید (مثل انتخاب‌گر تاریخ/ساعت و فایل
`static/css/datetime-picker.css`) روی نصب موجود:

```bash
git pull                      # یا فایل‌های جدید را جایگزین کنید
./restart.sh                  # collectstatic + restart
```

- `restart.sh` استاتیک‌ها را خودکار جمع می‌کند؛ نیازی به اجرای دستی
  `collectstatic` نیست.
- اگر بعد از به‌روزرسانی هنوز `Server Error (500)` دیدید، احتمالاً نمونهٔ قدیمی
  هنوز روی پورت مانده است. `./stop.sh` اکنون آن را حذف می‌کند؛ دوباره
  `./restart.sh` را اجرا کنید.
- اگر وابستگی‌های پایتون عوض شده‌اند:
  `pip install --no-index --find-links=wheels -r requirements.txt`.
- اگر مدل‌ها عوض شده‌اند: `.venv/bin/python manage.py migrate`.
- برای سرویس systemd: `sudo systemctl restart health-companion.service`
  (این سرویس در هر بار اجرا خودش `migrate` و `collectstatic` را انجام می‌دهد).
- کش PWA با تغییر `CACHE_VERSION` در `static/sw.js` به‌روز می‌شود؛ در مرورگر
  یک‌بار صفحه را رفرش کنید.

---

## ۴) ساختار پروژه

```
health/
├── manage.py
├── install.sh · start.sh · stop.sh · restart.sh · uninstall.sh
├── .env.example · requirements.txt · wheels/
├── config/
│   ├── settings/{base,dev,prod}.py   # تنظیمات پایه/توسعه/تولید
│   ├── urls.py                       # مسیرهای اصلی + تعریف زبان
│   ├── wsgi.py / asgi.py
├── apps/
│   ├── accounts/     # ورود/خروج، گذرواژه، پروفایل، ساخت مدیر
│   ├── tracking/     # ۱۰ مدل داده + CRUD + فرم‌ها + seed_demo
│   ├── dashboard/    # سرویس‌های آمار، نمرهٔ سلامت، JSON، sw.js
│   ├── reports/      # فیلترها، ستون‌های گزارش، CSV/HTML/HTMX
│   ├── localization/ # لایهٔ دو‌زبانه (ترجمه، تاریخ، ارقام، middleware)
│   ├── jalali_utils.py       # تبدیل/پارس/فرمت تاریخ شمسی
│   ├── jalali_form_fields.py # فیلدهای فرم ورودی تاریخ
│   └── jalali_admin.py       # ویجت تاریخ شمسی در پنل مدیریت
├── templates/        # قالب‌های HTML
├── static/           # CSS/JS/فونت/کتابخانه‌های محلی + PWA
├── media/            # فایل‌های آپلودی
├── docs/             # همین مستندات (fa.md, en.md)
└── deployment/       # اسکریپت systemd + نمایش اطلاعات دسترسی
```

---

## ۵) تنظیمات (`config/settings/`)

### `base.py`
- `BASE_DIR`، خواندن `.env` با `django-environ`.
- `INSTALLED_APPS`: اپ‌های جنگو + `django_filters` + چهار اپ پروژه.
- `MIDDLEWARE`: ترتیب مهم است — `LocaleMiddleware` و بعد از آن
  `apps.localization.middleware.LocalizationMiddleware`.
- `TEMPLATES`: شامل `django.template.context_processors.i18n` و
  `apps.localization.context_processors.app_globals` (تاریخ/ساعت امروز).
- دیتابیس: از `DATABASE_URL` (پیش‌فرض SQLite؛ PostgreSQL با همان متغیر).
- بومی‌سازی: `LANGUAGE_CODE="fa"`، `LANGUAGES=[fa,en]`، `TIME_ZONE="Asia/Tehran"`،
  `USE_I18N=True`، `USE_TZ=True`، `LOCALE_PATHS`.
- استاتیک/مدیا، امنیت (`X_FRAME_OPTIONS`, کوکی‌ها, HSTS) و `AUTH`/`LOGIN_*`.

### `dev.py`
`DEBUG=True` و فعال‌سازی debug قالب‌ها.

### `prod.py`
`DEBUG=False` و استفاده از `CompressedManifestStaticFilesStorage` برای WhiteNoise.

### متغیرهای `.env`

| متغیر | پیش‌فرض | کاربرد |
|---|---|---|
| `DJANGO_SECRET_KEY` | تصادفی | کلید امنیتی (الزامی در تولید) |
| `DJANGO_DEBUG` | 0 در prod | حالت اشکال‌زدایی |
| `DJANGO_ALLOWED_HOSTS` | `*` | دامنه/آی‌پی‌های مجاز (با کاما)؛ `*` برای LAN/VPS بدون خطای 400 |
| `DATABASE_URL` | sqlite | `sqlite:///db.sqlite3` یا `postgres://…` |
| `APP_HOST` / `APP_PORT` | 0.0.0.0 / 8001 | آدرس bind گونیکورن |
| `GUNICORN_WORKERS` | 3 | تعداد worker |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | admin / admin+123 | فقط در نصب |
| `SECURE_SSL_REDIRECT` و… | 0 | امنیت HTTPS در تولید |

---

## ۶) مدل‌های داده (`apps/tracking/models.py`)

همهٔ مدل‌ها از `TimeStampedModel` ارث می‌برند (`created_at`، `updated_at`).

| مدل | فیلدهای اصلی | نکته |
|---|---|---|
| `Profile` | `user` (OneToOne)، `birth_date`، `height_cm`، `gender`، `location`، اهداف آب/کالری | با سیگنال خودکار ساخته می‌شود. `age` و `height_m` محاسباتی‌اند. |
| `WeightLog` | `weight_kg`، `measured_at` | `bmi` محاسباتی (از قد پروفایل). |
| `WaterLog` | `amount_ml`، `logged_at` | — |
| `Ingredient` | `name` (یکتا)، کالری/درشت‌مغذی‌ها per 100g | کتابخانهٔ مواد غذایی |
| `FoodIngredient` | `food`، `ingredient`، `amount_grams` | `calories` محاسباتی |
| `FoodLog` | `meal_type`، `title`، `ingredients` (M2M via FoodIngredient)، `logged_at`، `location` | `total_calories` محاسباتی |
| `ExerciseLog` | `exercise_type`، `start_time`، `end_time`، `intensity`، `location` | `duration_minutes`، `calories_burned` |
| `SleepLog` | `bedtime`، `wake_time`، `quality` (۱–۵) | `sleep_duration_hours` |
| `SupplementLog` | `kind`، `name`، `dosage`، `unit`، `scheduled_time`، `status`، `taken_at` | `is_taken`، `day` |
| `StressLog` | `level` (۱–۱۰)، `note`، `logged_at` | — |

**قاعدهٔ مهم**: هیچ‌کدام از مقادیر محاسباتی (سن، BMI، کالری، مدت‌ها) در دیتابیس
ذخیره نمی‌شوند؛ همیشه `@property` هستند. تاریخ‌ها همیشه **میلادی/UTC-aware**
ذخیره می‌شوند و فقط در نمایش به شمسی تبدیل می‌شوند.

### جداسازی داده بین کاربران
همهٔ ویوها queryset را به `request.user` محدود می‌کنند؛ دسترسی به رکورد دیگران
`404` می‌دهد (تست‌شده در `apps/tracking/tests/`).

---

## ۷) مسیرها (URLs)

| مسیر | نام | توضیح |
|---|---|---|
| `/` | `dashboard:home` | داشبورد |
| `/data.json` | `dashboard:data` | دادهٔ JSON نمودارها |
| `/offline/` | `dashboard:offline` | صفحهٔ انتظار آفلاین |
| `/sw.js` | `dashboard:sw` | Service Worker در ریشه |
| `/accounts/login/` | `accounts:login` | ورود |
| `/accounts/logout/` | `accounts:logout` | خروج (POST) |
| `/accounts/password-change/` | `accounts:password_change` | تغییر گذرواژه |
| `/accounts/profile/` | `accounts:profile` | ویرایش پروفایل |
| `/track/<domain>/` | `tracking:<domain>_list` | لیست ثبت‌ها |
| `/track/<domain>/new/` | `tracking:<domain>_create` | ثبت جدید |
| `/track/<domain>/<pk>/edit/` | `tracking:<domain>_update` | ویرایش |
| `/track/<domain>/<pk>/delete/` | `tracking:<domain>_delete` | حذف |
| `/reports/` | `reports:index` | فهرست گزارش‌ها |
| `/reports/<slug>/` | `reports:report` | یک گزارش (HTML/HTMX/CSV) |
| `/i18n/setlang/` | `set_language` | تغییر زبان استاندارد جنگو |
| `/admin/` | — | پنل مدیریت جنگو |

`<domain>` یکی از: `weight`, `water`, `food`, `exercise`, `sleep`,
`supplements`, `stress`, `ingredients`.

---

## ۸) سیستم دو‌زبانه (فارسی / انگلیسی)

### چرا این معماری؟
متن‌ها در ده‌ها قالب و کلاس پایتون پخش شده‌اند. برای اینکه بدون بازنویسی همهٔ
قالب‌ها کل رابط به انگلیسی برگردد، از ترکیب زیر استفاده شده است:

```
LocaleMiddleware (انتخاب زبان)
        ↓
LocalizationMiddleware (ترجمهٔ خودکار HTML در حالت en)
        ↓
قالب‌ها + tr() در پایتون + فیلتر |tr در قالب‌ها
```

### اجزای `apps/localization/`

| فایل | نقش |
|---|---|
| `translations.py` | دیکشنری `EN` (فارسی → انگلیسی) + `translate()` و `tr()` |
| `middleware.py` | پارس HTML و ترجمهٔ text-nodeها و attributeهای `title`/`aria-label`/`placeholder`/`alt`. `<script>` و `<style>` هرگز دست نمی‌خورند. الگوهای مرکب مثل `Select X to change` هم پشتیبانی می‌شوند. |
| `dates.py` | `is_english()`، `local_date()`، `local_datetime()`، `local_short_date()` — فارسی: شمسی، انگلیسی: میلادی |
| `formatting.py` | `local_digits()` و `local_number()` — ارقام فارسی/لاتین |
| `context_processors.py` | `APP_LANG`، `APP_IS_ENGLISH`، `CURRENT_DATE_DISPLAY`، `CURRENT_TIME_DISPLAY` |

### چطور یک رشتهٔ جدید را دوزبانه کنم؟
1. اگر رشته **پویا** است (در ویو/سرویس ساخته می‌شود) → در پایتون `tr("متن")`.
2. اگر در **قالب** است → `{{ "متن"|tr }}` (پس از `{% load i18n_tags %}`).
3. اگر رشتهٔ **ثابت HTML** است → کافی است به `EN` در `translations.py` اضافه شود؛
   middleware خودش ترجمه می‌کند.
4. اگر رشتهٔ داخل **JavaScript** است → `'{{ "متن"|tr|escapejs }}'`.

> میان‌افزار فقط متنی را ترجمه می‌کند که **دقیقاً** برابر یک کلید باشد؛ بنابراین
> نام غذا، یادداشت و دادهٔ کاربر دست‌نخورده می‌ماند.

### انتخاب زبان در UI
در سربرگ، آیکن 🌐 یک منوی کشویی با «فارسی» و «English» باز می‌کند. فرم‌ها به
`/i18n/setlang/` POST می‌کنند؛ جنگو زبان را در سشن/کوکی `django_language`
ذخیره می‌کند. `base.html` از `LANGUAGE_BIDI` برای `dir` و انتخاب
`bootstrap.rtl.min.css` یا `bootstrap.min.css` استفاده می‌کند.

### تست‌های دوزبانه
`apps/localization/tests/test_i18n.py` موارد زیر را بررسی می‌کند:
حذف کامل ثبت‌نام، شمسی بودن تاریخ در فارسی، میلادی بودن آن در انگلیسی، ترجمهٔ
داشبورد، تغییر برگشتی زبان، فرم‌های میلادی در انگلیسی و فرمان `create_admin`.

---

## ۹) تاریخ شمسی و ساعت زنده

### `apps/jalali_utils.py`
تنها محل تبدیل تاریخ: `to_jalali`، `parse_jalali` (ورودی شمسی → میلادی)،
`jalali_date`، `jalali_datetime`، `jalali_short`، `to_persian_digits`، `fa_weekday`.
`parse_jalali` سال‌های میلادی بزرگ‌تر از ۱۶۰۰ را هم می‌پذیرد تا فرم‌های انگلیسی
کار کنند.

### `apps/jalali_form_fields.py`
`JalaliDateField` / `JalaliDateTimeField` ورودی متنی شمسی را پارس می‌کنند.
`JalaliDateTimeInput` بر اساس زبان فعال رفتار می‌کند:
- فارسی: placeholder شمسی + تقویم بازشونده (`data-jalali-datepicker`).
- انگلیسی: placeholder `YYYY-MM-DD HH:MM` و **بدون** تقویم شمسی.

### انتخاب‌گر تاریخ/ساعت (سبک HandyControl)
`static/js/jalali_picker.js` یک پنجرهٔ واحد با تقویم ماه و صفحهٔ ساعتِ
عقربه‌ای می‌سازد:
- فارسی: تقویم جلالی، نام ماه‌ها/روزها و ارقام فارسی، شروع هفته از شنبه.
- انگلیسی: تقویم میلادی، برچسب‌های انگلیسی و شروع هفته از یکشنبه.
- انتخاب ماه با کلیک روی عنوان، ساعت/دقیقه با صفحهٔ عقربه‌ای یا ورودی عددی،
  دکمه‌های «اکنون» و «پاک‌کردن» و «تأیید».
- مقدار نوشته‌شده در input دقیقاً همان قالبِ پارس سمت سرور است
  (`۱۴۰۴/۰۸/۱۹ ۱۴:۳۵` در فارسی و `2026-12-10 14:35` در انگلیسی).
- استایل در `static/css/datetime-picker.css` است و همهٔ رنگ‌ها/فونت را از
  متغیرهای `theme.css` می‌گیرد؛ بنابراین در حالت روشن و تیره هماهنگ می‌ماند.

### `apps/tracking/templatetags/jalali_tags.py`
فیلترهای قالب:
- `|jalali` → `local_date` (شمسی/میلادی بر اساس زبان)
- `|jalali_datetime` → `local_datetime`
- `|jalali_short` → `local_short_date`
- `|fa_digits` → `local_digits`
- `|fa_weekday`
- نسخه‌های همیشه‌شمسی: `|jalali_always`، `|jalali_datetime_always`،
  `|jalali_short_always`، `|fa_digits_always`

### ساعت زنده
`static/js/clock.js` هر ثانیه ساعت و تاریخ را با `Intl.DateTimeFormat` به‌روز
می‌کند:
- فارسی: `fa-IR` + `calendar: 'persian'`
- انگلیسی: `en-GB`
مقدار اولیه (بدون JS) از `context_processors.app_globals` می‌آید.

---

## ۱۰) داشبورد و نمرهٔ سلامت

- `apps/dashboard/services.py`:
  - `build_summary(user)` خلاصهٔ امروز (آب، کالری، ورزش، خواب، دارو، استرس).
  - `health_score(...)` نمرهٔ ۰–۱۰۰ با وزن‌های: آب ۲۵، خواب ۲۵، ورزش ۲۰،
    استرس ۱۵، دارو ۱۵. اجزای بدون داده از میانگین حذف و وزن‌ها بازمقیاس می‌شوند.
  - `chart_series(user)` سری‌های نمودار (وزن/آب/خواب/ورزش/استرس/وعده‌ها).
  - برچسب‌ها و واحدها با `tr()` و اعداد با `local_number()` ساخته می‌شوند.
- `apps/dashboard/views.py`: `DashboardHomeView`، `ChartDataView`
  (`/data.json`)، `OfflineView`، `service_worker`.
- `templates/dashboard/home.html`: کارت‌ها + ۶ نمودار Chart.js. برچسب‌های JS با
  `{{ "…"|tr|escapejs }}` ترجمه می‌شوند.

فرمول دقیق نمره:

| جزء | وزن | امتیاز |
|---|---|---|
| 💧 آب | ۲۵ | درصد پیشرفت هدف (سقف ۱۰۰) |
| 🌙 خواب | ۲۵ | ۷ تا ۹ ساعت = ۱۰۰؛ هر ساعت انحراف ۳۰ نمره جریمه |
| 🤸 ورزش | ۲۰ | نسبت به هدف ۳۰ دقیقه (سقف ۱۰۰) |
| 💠 استرس | ۱۵ | وارون: سطح ۱ → ۱۰۰، سطح ۱۰ → ۰ |
| 💊 دارو | ۱۵ | «مصرف‌شده» ÷ (مصرف‌شده + صرف‌نظر) |

---

## ۱۱) گزارش‌ها و CSV

- `apps/reports/registry.py`: تعریف هر گزارش (نام، ستون‌ها، سازندهٔ ردیف).
  فرمت ستون‌ها: `text`، `number`، `jalali_date`، `jalali_datetime`.
- `apps/reports/filters.py`: `FilterSet` اختصاصی هر مدل (بازهٔ تاریخ، نوع، شدت…).
- `apps/reports/views.py`:
  - `?csv=1` → خروجی CSV با BOM برای اکسل؛ سرصفحه و مقادیر با `translate()`.
  - درخواست HTMX → فقط پنل جدول برمی‌گردد (بدون رفرش).
  - بدون JS → صفحهٔ کامل با پارامترهای GET.
- تاریخ‌ها با `local_date`/`local_datetime` و اعداد با `local_number` رندر می‌شوند.

---

## ۱۲) حساب‌ها و مدیریت

### ورود/خروج و پروفایل
`apps/accounts/`: `SignInView`، `SignOutView` (فقط POST)،
`PasswordChangeScreenView`، `ProfileEditView`. **ثبت‌نام عمومی حذف شده است**؛
لینک/مسیر/قالب/فرم آن دیگر وجود ندارد.

### ساخت مدیر
`apps/accounts/management/commands/create_admin.py`

```bash
python manage.py create_admin                 # admin / admin+123
python manage.py create_admin --reset         # بازنشانی گذرواژه
python manage.py create_admin --username boss --password 'S3cret!'
```

- idempotent است: اگر کاربر باشد، گذرواژه را تغییر نمی‌دهد (مگر `--reset`).
- همیشه `is_staff` و `is_superuser` را تضمین می‌کند.

### پنل مدیریت
`templates/admin/base_site.html` ظاهر پنل را با فونت/تم پروژه هماهنگ می‌کند و
`apps/jalali_admin.py` ویجت تاریخ شمسی را به پنل اضافه می‌کند.

---

## ۱۳) آفلاین و PWA

- `static/manifest.json` + `static/sw.js` (سرو از `/sw.js` برای اسکوپ کامل).
- Service Worker پوستهٔ اپ (CSS/JS/فونت/vendors) را precache می‌کند؛ صفحات
  network-first با fallback کش‌شده و `/offline/` برای حالت بدون شبکه.
- هیچ URL خارجی (CDN) در قالب‌ها/JS/CSS نیست؛ فقط هدر لایسنس فایل‌های vendor.
- نصب آفلاین: همهٔ wheelها در `wheels/` و همهٔ assetها در `static/vendor/`.

### نصب روی گوشی
صفحه را در مرورگر باز کنید → منوی مرورگر → «افزودن به صفحهٔ اصلی».

---

## ۱۴) تست‌ها

```bash
.venv/bin/python manage.py test
```

پوشش: محاسبات مدل، جداسازی داده، CRUD و فرم‌ست غذا، سرویس‌های داشبورد و نمره،
JSON، فیلتر/CSV/HTMX/صفحه‌بندی گزارش، احراز هویت، تبدیل رفت‌وبرگشت تاریخ شمسی،
دوزبانه بودن و حذف ثبت‌نام، و فرمان `create_admin`.

اجرای فقط تست‌های دوزبانه:

```bash
.venv/bin/python manage.py test apps.localization
```

---

## ۱۵) نگهداری و تغییرات رایج

| می‌خواهم… | کجا |
|---|---|
| متن انگلیسی یک عبارت را عوض کنم | `apps/localization/translations.py` → `EN` |
| رشتهٔ پویای جدید اضافه کنم | در پایتون `tr("…")` |
| رشتهٔ جدید در قالب | `{% load i18n_tags %}` سپس `{{ "…"|tr }}` |
| فرم/فیلد جدید ثبت کنم | `apps/tracking/models.py` + `forms.py` + `views.py` + `urls.py` + قالب |
| گزارش جدید بسازم | `apps/reports/registry.py` (ثبت در `REPORTS`) |
| هدف/وزن نمرهٔ سلامت را عوض کنم | `apps/dashboard/services.py` (`WEIGHT_*`) |
| پورت/میزبان را عوض کنم | `.env` (`APP_PORT`, `APP_HOST`) |
| کاربر مدیر بسازم | `python manage.py create_admin` |
| دادهٔ نمونه بسازم | `python manage.py seed_demo` |

پس از تغییر مدل‌ها:

```bash
.venv/bin/python manage.py makemigrations
.venv/bin/python manage.py migrate
```

پس از تغییر استاتیک در تولید:

```bash
./restart.sh                       # خودش collectstatic را اجرا می‌کند
# یا به‌صورت دستی:
.venv/bin/python manage.py collectstatic --noinput
```

---

## ۱۶) رفع اشکال

| مشکل | راه‌حل |
|---|---|
| `python3-venv` نیست | `sudo apt install python3-venv` |
| نصب آفلاین خطا می‌دهد | مطمئن شوید `wheels/` کامل است و با `--no-index` نصب می‌کند |
| پورت اشغال است | `APP_PORT` را در `.env` عوض کنید |
| `Server Error (500)` بلافاصله بعد از `./restart.sh` | یک gunicorn قدیمی هنوز پورت را گرفته است؛ `./stop.sh` و سپس `./restart.sh` (اکنون خودکار است) و بررسی `ss -ltnp \| grep ':8001'` |
| سرویس بالا نمی‌آید | `logs/error.log` را ببینید |
| استاتیک‌ها لود نمی‌شوند | `collectstatic --noinput` و `restart.sh` |
| تاریخ شمسی قبول نمی‌شود | قالب `۱۴۰۴/۰۸/۱۹` یا `۱۴۰۴-۰۸-۱۹`؛ ارقام فارسی هم مجاز است |
| زبان عوض نمی‌شود | کوکی `django_language` را پاک کنید و دوباره انتخاب کنید |
| `admin` وارد نمی‌شود | `python manage.py create_admin --reset` |

---

## ۱۷) امنیت در تولید

- `DJANGO_DEBUG=0` و `DJANGO_SECRET_KEY` تصادفی.
- `DJANGO_ALLOWED_HOSTS` را به دامنه/آی‌پی واقعی محدود کنید.
- در صورت HTTPS: `SECURE_SSL_REDIRECT=1`، `SESSION_COOKIE_SECURE=1`،
  `CSRF_COOKIE_SECURE=1` و در صورت نیاز HSTS.
- پیش از انتشار: `.venv/bin/python manage.py check --deploy`.
- گذرواژهٔ پیش‌فرض `admin+123` را فوراً تغییر دهید.
