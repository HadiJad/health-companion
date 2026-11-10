vim .env => add Server VPS ip not need port
vim config/settings/base.py +. add Server VPS ip not need port
for change settings => vim config/settings/base.py
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
mkdir wheels
pip download -r requirements.txt -d wheels
pip download -r requirements.txt -i https://mirror-pypi.runflare.com/simple -d wheels # internet limited tahrim
pip download pytest-django -i https://mirror-pypi.runflare.com/simple -d wheels # internet limited tahrim
pip install --no-index --find-links=wheels -r requirements.txt
pip install -r requirements.txt -i https://mirror-pypi.runflare.com/simple # internet limited tahrim
pip install pytest-django -i https://mirror-pypi.runflare.com/simple  # internet limited tahrim

cp .env.example .env       # dev defaults work; prod vars documented in it
python manage.py migrate
python manage.py seed_demo  # 30 days of demo data (idempotent)
python manage.py runserver
python manage.py createsuperuser
python manage.py changepassword admin

# سلامت‌یار 🫀 — ردیاب جامع شخصی سلامت

وب‌اپلیکیشن فارسی/راست‌به‌چپ (RTL) برای ثبت و پیگیری روزانه سلامت: وزن، آب، تغذیه، ورزش، خواب، دارو/مکمل و استرس — همراه داشبوردِ نموداری، «نمره سلامت» و گزارش‌های فیلترشدنی با خروجی CSV.

**کاملاً آفلاین**: همه کتابخانه‌ها (Bootstrap RTL، Chart.js، HTMX) و قلم (Vazirmatn) به‌صورت محلی در `static/vendor` قرار دارند و هیچ درخواستی به CDN یا سرویس خارجی ارسال نمی‌شود. صفحه داشبورد با کمک Service Worker حتی بدون اینترنت باز می‌شود.

---

## امکانات

- **نظام کاربری کامل**: ثبت‌نام (با تأیید گذرواژه)، ورود/خروج، تغییر گذرواژه، ویرایش پروفایل (قد، تاریخ تولد، اهداف روزانه…)
- **ثبت روزانه** برای ۷ حوزه: وزن، آب، غذا (با فرم‌ست مواد غذایی)، ورزش، خواب، دارو/مکمل، استرس
- **محاسبات هرگز ذخیره نمی‌شوند**: سن، BMI، مدت تمرین/خواب و کالری همه property محاسباتی‌اند
- **داشبورد**: کارت‌های خلاصه امروز + ۶ نمودار Chart.js + حلقه نمره سلامت ۰ تا ۱۰۰
- **نمره سلامت** — فرمول مستند در `apps/dashboard/services.py`:

  | جزء | وزن | نحوه امتیاز |
  |---|---|---|
  | 💧 آب | ۲۵ | درصد پیشرفتِ هدف روزانه (سقف ۱۰۰) |
  | 🌙 خواب | ۲۵ | ۷ تا ۹ ساعت = کامل؛ هر ساعت انحراف ۳۰ نمره جریمه |
  | 🤸 ورزش | ۲۰ | نسبت به هدف ۳۰ دقیقه (سقف ۱۰۰) |
  | 💠 استرس | ۱۵ | وارون: سطح ۱ → ۱۰۰ و سطح ۱۰ → ۰ |
  | 💊 دارو | ۱۵ | نسبت «مصرف‌شده» به وضعیت‌های قطعی (مصرف/صرف‌نظر) |

  اجزای بدون داده از معدل‌گیری کنار می‌روند و وزن باقی اجزا بازمقیاس می‌شود.
- **گزارش‌ها**: FilterSet اختصاصی برای هر مدل، فیلترکردن با HTMX بدون رفرش (بدون JS هم کار می‌کند)، خروجی CSV با UTF-8 BOM برای اکسل، صفحه‌بندی روی همه جدول‌ها
- **PWA آفلاین**: `manifest.json` + سرویس‌ورکر با پیش‌کشی پوسته اپ
- **RTL کامل و موبایل‌اول**، پیام‌های سیستم فارسی، تم یکدست

## پشته فناوری

Python 3.11+ (تست‌شده روی 3.14) · Django 5.2 LTS · SQLite (توسعه) / PostgreSQL (تولید با `DATABASE_URL`) · django-filter · django-environ · jdatetime · WhiteNoise · Bootstrap 5 RTL · Chart.js · HTMX — همه وابستگی‌های فرانت به‌صورت **فایل محلی**

## ساختار پروژه

```
health/
├── manage.py
├── requirements.txt
├── .env.example
├── config/
│   ├── settings/{base,dev,prod}.py
│   └── urls.py / wsgi.py / asgi.py
├── apps/
│   ├── accounts/        # ثبت‌نام، ورود/خروج، پروفایل + سیگنال ساخت Profile
│   ├── tracking/        # ۱۰ مدل + CRUD + فرم‌ها + مدیریت seed_demo
│   ├── dashboard/       # سرویس‌های خلاصه/نمره/سری نمودارها + JSON + sw.js
│   ├── reports/         # FilterSetها، registry ستون‌ها، ویو HTML/HTMX/CSV
│   ├── jalali_utils.py      # تبدیل/پارس/فرمت تاریخ شمسی (تنها محل پیاده‌سازی)
│   └── jalali_form_fields.py # فیلدهای فرمِ ورودی شمسی (فرم ثبت سریع + گزارش‌ها)
├── templates/           # همه قالب‌ها (فارسی/RTL)
├── static/
│   ├── vendor/          # bootstrap.rtl.min.css، chart.umd.min.js، htmx.min.js، Vazirmatn.woff2 …
│   │                     # (فونت‌ها در static/vendor/fonts/)
│   ├── css/app.css · js/app.js
│   ├── manifest.json · sw.js  (PWA)
│   └── images/icons
└── media/               # (جای فایل‌های آپلودی، فعلاً خالی)
```

## راه‌اندازی سریع (توسعه)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt          # اگر pypi بسته است: pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
cp .env.example .env                     # سپس SECRET_KEY و… را تنظیم کنید
python manage.py migrate
python manage.py createsuperuser         # اختیاری، برای بخش مدیریت مواد غذایی
python manage.py seed_demo               # ۳۰ روز داده نمونه برای کاربر demo
python manage.py runserver
```

سپس در مرورگر: `http://127.0.0.1:8000/`

**کاربر دمو:** نام کاربری `demo` / گذرواژه `demo1234` (پس از `seed_demo`)

### دستورات پرکاربرد

| دستور | کار |
|---|---|
| `python manage.py seed_demo` | ساخت ۳۰ روز داده دمو (idempotent) |
| `python manage.py seed_demo --fresh` | حذف دموی قبلی و ساخت دوباره |
| `python manage.py test` | اجرای همه ~۱۶۰ تست (مدل، ویو، سرویس، گزارش، احراز هویت، تاریخ شمسی) |
| `python manage.py check` / `manage.py check --deploy` | بررسی سلامت پیش از انتشار |

### ورودی تاریخ شمسی

همهٔ فرم‌های ثبت سریع و فیلترهای گزارش‌ها تاریخ را به‌صورت شمسی می‌گیرند و نمایش می‌دهند:

- قالب: `۱۴۰۴/۰۸/۱۹` — با یا بدون ساعت: `۱۴۰۴/۰۸/۱۹ ۱۴:۰۵` (ارقام فارسی هم پذیرفته است؛ جداکننده `/` یا `-`)
- تبدیل به میلادی جنگو داخل فرم انجام می‌شود و پایگاه داده همیشه میلادی می‌ماند (ISO-8601).
- تاریخ نامعتبر (مثل «۳۱ مهر») پیام خطای فارسی دقیق می‌دهد.
- در فیلترهای «تا تاریخ» اگر ساعت ننویسید، تا پایان همان روز (۲۳:۵۹:۵۹) محاسبه می‌شود.

## آزمون‌ها

```bash
python manage.py test
```

پوشش شامل: محاسبات مدل (سن/BMI/کالری/مدت‌ها)، **جداسازی داده بین کاربران** (تلاش برای دسترسی به رکورد دیگران → 404)، CRUD و فرم‌ست غذا، سرویس خلاصه و نمره سلامت، JSON داشبورد، فیلترها/CSV/HTMX/صفحه‌بندی گزارش‌ها، چرخه احراز هویت و **تبدیل رفت‌وبرگشت تاریخ شمسی** (شامل سال کبیسه و اسفند ۳۰، ورودی شمسیِ فرم‌ها/فیلترها و خروجی CSV/تمپلیت‌فلترها).

## استقرار (پروڈاکشن)

### سرویس systemd (شروع خودکار پس از ری‌بروت)

```bash
sudo bash deployment/install_systemd.sh
```

این اسکریپت فایل `/etc/systemd/system/django_health.service` را از مسیر واقعی پروژه می‌سازد
(کاربر/گروه کاربر فعلی، venv پروژه، پورت 8001 با `gunicorn` روی `0.0.0.0:8001` —
از هر دو آدرس `127.0.0.1:8001` و `193.151.151.247:8001` قابل دسترس است)،
سپس `daemon-reload` و `enable --now` را انجام می‌دهد و پیش از شروع، مایگریشن و
collectstatic را هم اجرا می‌کند.

```bash
systemctl status django_health.service      # وضعیت سرویس
journalctl -u django_health.service -f      # لاگ زنده
sudo systemctl restart django_health.service  # پس از تغییر کد
```

### متغیرهای محیطی تولید
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS="your-domain.com"
DATABASE_URL="postgres://user:pass@127.0.0.1:5432/health_db"
# اگر کل سایت فقط-HTTPS است:
SECURE_SSL_REDIRECT=1
SESSION_COOKIE_SECURE=1
CSRF_COOKIE_SECURE=1
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=1
SECURE_HSTS_PRELOAD=1
```

```bash
DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py migrate
DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py collectstatic --noinput
# سپس با P waitress/gunicorn + WhiteNoise اجرا کنید
```

- فایل‌های استاتیک در تولید با `CompressedManifestStaticFilesStorage` (فشرده‌سازی gzip/deflate + hash در نام فایل) سرو می‌شوند.
- `X_FRAME_OPTIONS=DENY`، کوکی‌های HTTPOnly، پشتیبانی SSLredirect/کوکی امن همه از `.env` قابل کنترل است.
- `manage.py check --deploy` با این متغیرها **بدون هیچ هشدار** می‌گذرد.

## آفلاین/PWA

- `sw.js` در ریشه (`/sw.js`) سرو می‌شود تا اسکوپ کل دامنه را بگیرد.
- پوسته اپ CSS/JS/vendors/فونت‌ها precache می‌شوند؛ صفحات network-first و `data.json` با fallback کش کار می‌کند؛ صفحه انتظار در `/offline/`.
- هیچ URL خارجی‌ای در قالب‌ها/اسکریپت‌ها/استایل‌ها نیست (فقط سربرگ لایسنس داخل فایل‌های فروشنده).
