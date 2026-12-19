# مستندات کامل سلامت یار (فارسی)

> این سند مرجع کامل پروژه است: نصب، اجرا، ساختار کد، هر ماژول، سیستم دو‌زبانه،
> تاریخ شمسی/میلادی، آفلاین بودن، تست‌ها و نگهداری. برای نسخهٔ انگلیسی:
> [`docs/en.md`](en.md).

---

## ۱) سلامت یار چیست؟

سلامت یار یک وب‌اپلیکیشن **کاملاً آفلاین** برای ثبت و پیگیری روزانهٔ سلامت شخصی است.
هفت حوزهٔ ثبت دارد: وزن، آب، غذا، ورزش، خواب، دارو/مکمل و استرس؛ به‌همراه
داشبورد نموداری، **بیوریتم و مقایسهٔ آن با شخص دیگر**، «نمرهٔ سلامت» روزانه و
گزارش‌های فیلترشدنی با خروجی CSV.

ویژگی‌های کلیدی:

- **دو‌زبانه**: فارسی (راست‌به‌چپ، تقویم شمسی) و انگلیسی (چپ‌به‌راست، تقویم میلادی).
- **انتخاب خودکار زبان بر اساس کشور IP**: IP ایران → فارسی، IP غیرایران → انگلیسی
  (کاملاً آفلاین و با حفظ انتخاب دستی کاربر از منوی 🌐).
- **برنامه غذایی هوشمند**: ثبت غذاهای دلخواه به تفکیک صبحانه/ناهار/شام و ساخت
  برنامهٔ هفتگی، ماهانه (شمسی)، فصلی یا بازهٔ دلخواه؛ بدون تکرار هیچ غذایی در طول
  هفته و با چرخش تنوع بین هفته‌ها.
- **بیوریتم پیشرفته**: صفحهٔ مستقل `/biorhythm/` با تحلیل کامل چرخه‌های اصلی
  (فیزیکی ۲۳، عاطفی ۲۸، ذهنی ۳۳ روز) و فرعی (معنوی ۵۳، آگاهی ۴۸،
  زیبایی‌شناسی ۴۳، شهودی ۳۸ روز) + میانگین سه چرخهٔ اصلی، کمینه/بیشینهٔ بازه و
  روزهای بحرانی؛ نمودار تعاملی با روشن/خاموش کردن هر چرخه، نمای پیش‌فرض یک ماه
  گذشته تا یک ماه آینده (و ۲ تا ۳ ماه آینده)، چاپ/PDF و مقایسه با شخص دیگر با
  ذخیرهٔ تاریخ تولد و نمودار تفاوت؛ کاملاً آفلاین.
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
4. تبدیل `APP_HOST` حلقه‌ای (`127.0.0.1`، `localhost`، `::1`) در `.env` به
   `0.0.0.0` تا آدرس سرور (نه فقط `127.0.0.1`) در دسترس باشد، و تلاش برای باز
   کردن `APP_PORT` در فایروال فعال (`ufw`/`firewalld`).
5. توقف هر نمونهٔ جاماندهٔ gunicorn روی پورت، اجرای `migrate` و `collectstatic`
   (استاتیک‌ها محلی‌اند) و بررسی تنظیمات.
6. ساخت حساب مدیر پیش‌فرض `admin` با گذرواژهٔ `admin+123`.
7. قابل‌اجرا کردن `start.sh` / `stop.sh` / `restart.sh` / `update.sh` /
   `uninstall.sh` و اجرای سرویس در پایان (مگر با گزینهٔ `--no-start`).

در پایان نصب/اجرا، آدرس‌های محلی، شبکه (LAN) و VPS، آدرس bind، پورت و نام
کاربری/گذرواژهٔ مدیر نمایش داده می‌شود.

نصب بدون اجرای سرویس:

```bash
bash install.sh --no-start
```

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
./update.sh     # دریافت آخرین کد از GitHub + migrate/collectstatic + restart (بدون حذف داده)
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

- `start.sh`، `restart.sh` و `install.sh` مقدار حلقه‌ای `APP_HOST`
  (`127.0.0.1`، `localhost`، `::1`) را در `.env` پیش از اجرای gunicorn به
  `0.0.0.0` تغییر می‌دهند تا فایل‌های قدیمی `.env` دسترسی را به `127.0.0.1`
  محدود نکنند.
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

`install.sh` خودش `APP_HOST=0.0.0.0` را تنظیم/اصلاح می‌کند، تلاش می‌کند پورت را
در `ufw`/`firewalld` باز کند و سرویس را اجرا می‌کند. اگر آدرس سرور همچنان باز
نشد، پورت را در فایروال (و security group / port forwarding سرور VPS) باز کنید:

```bash
bash install.sh

# اگر فایروال فعال است (Ubuntu/Debian):
sudo ufw allow 8001/tcp
# firewalld:
sudo firewall-cmd --permanent --add-port=8001/tcp && sudo firewall-cmd --reload
```

سپس از هر دستگاه دیگر در شبکه:

```
http://<LAN-IP>:8001/
```

و روی VPS:

```
http://<SERVER-PUBLIC-IP>:8001/
```

`install.sh`، `start.sh` و `deployment/install_systemd.sh` آی‌پی محلی و عمومی را
خودکار تشخیص می‌دهند و همراه با آدرس bind، پورت، کاربر `admin` و گذرواژهٔ
`admin+123` نمایش می‌دهند. اگر آدرس bind برابر `127.0.0.1` بود، در `.env` مقدار
`APP_HOST=0.0.0.0` بگذارید و `./restart.sh` را اجرا کنید.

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
`deployment/install_systemd.sh` مقدار `APP_HOST` را اصلاح و `DJANGO_ALLOWED_HOSTS`
و `PORT` را از `.env` به سرویس منتقل می‌کند (gunicorn روی `0.0.0.0` bind
می‌شود).

### ۳٫۷ به‌روزرسانی نسخهٔ نصب‌شده

به‌روزرسانی کامل پروژه با یک فرمان انجام می‌شود:

```bash
./update.sh                   # یا: bash update.sh
```

`update.sh` این مراحل را به‌ترتیب انجام می‌دهد:

1. توقف سرویس در حال اجرا (یا `systemctl stop` اگر سرویس systemd فعال و قابل
   کنترل باشد).
2. ساخت پشتیبان از `.env` و `db.sqlite3` در
   `backups/update-YYYYMMDD-HHMMSS/` (اگر این فایل‌ها وجود داشته باشند).
3. دریافت آخرین کد شاخهٔ `main` از
   `https://github.com/HadiJad/health-companion.git`. اگر پوشه مخزن git نباشد،
   مخزن به‌صورت خودکار با همان remote مقداردهی می‌شود. فقط فایل‌های کدِ
   ردیابی‌شده جایگزین می‌شوند و **هیچ‌گاه `git clean` اجرا نمی‌شود**.
4. اگر تغییر کد محلی ردیابی‌شده باشد، ابتدا در `git stash` ذخیره و پس از
   به‌روزرسانی در صورت امکان بازگردانده می‌شود (در صورت تداخل، کد تمیز جدید حفظ
   و تغییرات در stash باقی می‌ماند).
5. به‌روزرسانی بسته‌های پایتون از `wheels/` (نصب آفلاین؛ در نبود wheels تلاش
   آنلاین)، سپس `migrate --noinput`، `collectstatic --noinput` و `manage.py check`.
6. ری‌استارت سرویس با `restart.sh` (یا `systemctl restart` در حالت systemd) و
   نمایش اطلاعات دسترسی.

**داده‌ها هرگز پاک نمی‌شوند**: `.env`، `db.sqlite3`، `media/`، `logs/`، `run/`
و `.venv/` حفظ می‌شوند؛ مایگریشن‌ها فقط تغییرات جدید دیتابیس را اعمال می‌کنند و
هیچ دستور flush/reset اجرا نمی‌شود.

گزینه‌های `update.sh`:

```bash
./update.sh --no-restart       # فقط کد/مایگریشن/استاتیک را به‌روز کن، سرویس را اجرا نکن
./update.sh --branch main      # انتخاب شاخه (پیش‌فرض: main)
./update.sh --repo URL         # انتخاب مخزن (پیش‌فرض: HadiJad/health-companion)
./update.sh --help             # راهنما
```

یا با متغیر محیطی: `UPDATE_BRANCH=main UPDATE_REPO_URL=... ./update.sh`.

> فقط دریافت کد از GitHub به اینترنت نیاز دارد؛ اجرای خود برنامه همچنان کاملاً
> آفلاین است. اگر تغییرات کد محلی ندارید، جایگزین دستی مراحل زیر هم ممکن است:
>
> ```bash
> git pull
> ./restart.sh
> ```

نکات تکمیلی:

- `restart.sh` استاتیک‌ها را خودکار جمع می‌کند؛ نیازی به اجرای دستی
  `collectstatic` نیست.
- اگر بعد از به‌روزرسانی هنوز `Server Error (500)` دیدید، احتمالاً نمونهٔ قدیمی
  هنوز روی پورت مانده است. `./stop.sh` اکنون آن را حذف می‌کند؛ دوباره
  `./restart.sh` را اجرا کنید.
- اگر مدل‌ها عوض شده‌اند، `update.sh` خودش `migrate` را اجرا می‌کند (برای برنامهٔ
  غذایی مایگریشن `0002_mealplan_mealplanfood_mealplanentry_and_more` و برای
  بیوریتم `biorhythm.0001_initial` اعمال می‌شود). اجرای دستی:
  `.venv/bin/python manage.py migrate`.
- به‌روزرسانی، فایل‌های استاتیک جدید از جمله `static/js/biorhythm.js` و استایل
  بیوریتم را هم `collectstatic` می‌کند؛ دادهٔ مقایسهٔ ذخیره‌شده در دیتابیس
  دست‌نخورده می‌ماند.
- برای استفاده از انتخاب خودکار زبان، در `.env` مقدار `GEO_LANGUAGE_ENABLED=1`
  را نگه دارید (یا برای غیرفعال‌سازی `0` بگذارید) و سپس `./restart.sh` را اجرا کنید.
  این قابلیت به هیچ بسته یا سرویس اینترنتی نیاز ندارد.
- برای سرویس systemd: اگر `update.sh` دسترسی sudo غیرتعاملی داشته باشد خودش
  `systemctl stop/restart health-companion.service` را انجام می‌دهد؛ در غیر این
  صورت پس از به‌روزرسانی دستی `sudo systemctl restart health-companion.service`
  را اجرا کنید (این سرویس در هر بار اجرا خودش `migrate` و `collectstatic` را
  انجام می‌دهد).
- کش PWA با تغییر `CACHE_VERSION` در `static/sw.js` به‌روز می‌شود؛ در مرورگر
  یک‌بار صفحه را رفرش کنید.

---

## ۴) ساختار پروژه

```
health/
├── manage.py
├── install.sh · start.sh · stop.sh · restart.sh · update.sh · uninstall.sh
├── .env.example · requirements.txt · wheels/
├── config/
│   ├── settings/{base,dev,prod}.py   # تنظیمات پایه/توسعه/تولید
│   ├── urls.py                       # مسیرهای اصلی + تعریف زبان
│   ├── wsgi.py / asgi.py
├── apps/
│   ├── accounts/     # ورود/خروج، گذرواژه، پروفایل، ساخت مدیر
│   ├── tracking/     # ۱۳ مدل داده + CRUD + فرم‌ها + برنامه غذایی + seed_demo
│   ├── dashboard/    # سرویس‌های آمار، نمرهٔ سلامت، کارت برنامه غذایی امروز، JSON (شامل بیوریتم)، sw.js
│   ├── biorhythm/    # مدل/فرم/ویو/سرویس/ادمین/تست‌های بیوریتم و مقایسه با شخص دیگر
│   ├── reports/      # فیلترها، ستون‌های گزارش، CSV/HTML/HTMX
│   ├── localization/ # لایهٔ دو‌زبانه (ترجمه، تاریخ، ارقام، middleware، geo.py + داده IP ایران)
│   ├── jalali_utils.py       # تبدیل/پارس/فرمت تاریخ شمسی
│   ├── jalali_form_fields.py # فیلدهای فرم ورودی تاریخ
│   └── jalali_admin.py       # ویجت تاریخ شمسی در پنل مدیریت
├── templates/        # قالب‌های HTML
├── static/           # CSS/JS/فونت/کتابخانه‌های محلی + PWA
├── media/            # فایل‌های آپلودی
├── docs/             # همین مستندات (fa.md, en.md)
└── deployment/       # اسکریپت systemd + نمایش اطلاعات دسترسی
```

مسیرهای جدید برنامهٔ غذایی: `apps/tracking/meal_plan_service.py` (منطق تولید
برنامه)، `apps/tracking/meal_plan_views.py` (ویوها)، قالب‌های
`templates/tracking/meal_plan_home.html` و `meal_plan_detail.html`، و مایگریشن
`apps/tracking/migrations/0002_mealplan_mealplanfood_mealplanentry_and_more.py`.
مسیرهای بیوریتم: `apps/biorhythm/services.py` (محاسبه، تحلیل، مقایسه و دادهٔ
داشبورد)، `apps/biorhythm/models.py` (مدل `BiorhythmComparison`)،
`apps/biorhythm/forms.py`، `apps/biorhythm/views.py`،
`apps/biorhythm/migrations/0001_initial.py`، قالب
`templates/biorhythm/home.html`، اسکریپت `static/js/biorhythm.js` و تست‌های
`apps/biorhythm/tests/`.
دادهٔ آفلاین تشخیص کشور در `apps/localization/data/iran_ip_ranges.txt` قرار دارد.

---

## ۵) تنظیمات (`config/settings/`)

### `base.py`
- `BASE_DIR`، خواندن `.env` با `django-environ`.
- `INSTALLED_APPS`: اپ‌های جنگو + `django_filters` + پنج اپ پروژه
  (`accounts`، `tracking`، `dashboard`، `reports`، `biorhythm`)؛ لایهٔ
  `apps.localization` از طریق middleware/context processor بارگذاری می‌شود.
- `MIDDLEWARE`: ترتیب مهم است — `SessionMiddleware`، سپس
  `apps.localization.geo.GeoLanguageMiddleware` (انتخاب خودکار زبان از کشور IP
  در نبود انتخاب دستی)، سپس `LocaleMiddleware` و بعد از آن
  `apps.localization.middleware.LocalizationMiddleware` (ترجمهٔ خودکار HTML در
  حالت انگلیسی). `GeoLanguageMiddleware` باید **قبل از** `LocaleMiddleware` و
  `LocalizationMiddleware` باید **بعد از** `LocaleMiddleware` باشد.
- `TEMPLATES`: شامل `django.template.context_processors.i18n` و
  `apps.localization.context_processors.app_globals` (تاریخ/ساعت امروز).
- دیتابیس: از `DATABASE_URL` (پیش‌فرض SQLite؛ PostgreSQL با همان متغیر).
- بومی‌سازی: `LANGUAGE_CODE="fa"`، `LANGUAGES=[fa,en]`، `TIME_ZONE="Asia/Tehran"`،
  `USE_I18N=True`، `USE_TZ=True`، `LOCALE_PATHS`؛ تنظیمات تشخیص خودکار زبان:
  `GEO_LANGUAGE_ENABLED` (از `.env`)، `GEO_LANGUAGE_IRAN="fa"`،
  `GEO_LANGUAGE_OTHER="en"` و `GEO_LANGUAGE_DEFAULT="fa"`.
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
| `GEO_LANGUAGE_ENABLED` | `1` در `.env.example` / `True` در کد | فعال/غیرفعال کردن انتخاب خودکار زبان از کشور IP (`0` = غیرفعال) |
| `APP_HOST` / `APP_PORT` | 0.0.0.0 / 8001 | آدرس bind گونیکورن |
| `GUNICORN_WORKERS` | 3 | تعداد worker |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | admin / admin+123 | فقط در نصب |
| `SECURE_SSL_REDIRECT` و… | 0 | امنیت HTTPS در تولید |

---

## ۶) مدل‌های داده (`apps/tracking/models.py`)

همهٔ مدل‌های حوزهٔ سلامت از `TimeStampedModel` در `apps/tracking/models.py` ارث
می‌برند (`created_at`، `updated_at`). مدل مقایسهٔ بیوریتم در
`apps/biorhythm/models.py` تعریف شده و `TimeStampedModel` مستقل خود را دارد.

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
| `MealPlanFood` | `user`، `meal_type` (صبحانه/ناهار/شام)، `name` | غذای دلخواه هر وعده؛ یکتا بر اساس `(user, meal_type, name)` |
| `MealPlan` | `user`، `title`، `period_type` (هفتگی/ماهانه/فصلی/بازه دلخواه)، `start_date`، `end_date` | `day_count` محاسباتی؛ index روی `(user, start_date)` |
| `MealPlanEntry` | `plan`، `date`، `meal_type`، `food` (`SET_NULL`)، `food_name` (snapshot) | یکتا بر اساس `(plan, date, meal_type)`؛ `display_name` نام به‌روز یا snapshot |
| `StressLog` | `level` (۱–۱۰)، `note`، `logged_at` | — |
| `BiorhythmComparison` | `user` (OneToOne، `related_name="biorhythm_comparison"`)، `name` (اختیاری تا ۱۲۰ نویسه)، `birth_date` | تاریخ تولد و نام شخص مقایسه برای هر کاربر؛ با حذف کاربر پاک می‌شود؛ مقادیر بیوریتم ذخیره نمی‌شوند. |

**قاعدهٔ مهم**: هیچ‌کدام از مقادیر محاسباتی (سن، BMI، کالری، مدت‌ها) در دیتابیس
ذخیره نمی‌شوند؛ همیشه `@property` هستند. تاریخ‌ها همیشه **میلادی/UTC-aware**
ذخیره می‌شوند و فقط در نمایش به شمسی تبدیل می‌شوند.

### جداسازی داده بین کاربران
همهٔ ویوها queryset را به `request.user` محدود می‌کنند؛ دسترسی به رکورد دیگران
`404` می‌دهد (تست‌شده در `apps/tracking/tests/`). این قاعده در برنامهٔ غذایی هم
برای غذاها، برنامه‌ها، نمایش جزئیات و حذف برقرار است. صفحهٔ بیوریتم نیز مدل
`BiorhythmComparison` را فقط با `user=request.user` می‌خواند، ذخیره و حذف می‌کند
(تست جداسازی کاربران در `apps/biorhythm/tests/test_views.py`).

### برنامه غذایی (سرویس و الگوریتم)
منطق تولید برنامه در `apps/tracking/meal_plan_service.py` است:

- کاربر ابتدا در `MealPlanFood` غذاهای دلخواه هر وعده (صبحانه/ناهار/شام) را وارد
  می‌کند؛ فرم `MealPlanFoodsForm` هر غذا را در یک خط می‌گیرد، خطوط خالی/تکراری
  داخل همان وعده را حذف می‌کند، طول نام را حداکثر ۱۲۰ نویسه می‌داند و با ذخیره،
  لیست هر وعده را جایگزین می‌کند (بدون دست‌زدن به کاربران دیگر).
- انواع دوره در `MealPlanGenerateForm`: `week` (هفتهٔ شنبه تا جمعه)، `month`
  (کل ماه شمسی شامل تاریخ مرجع)، `season` (کل فصل شمسی)، و `custom` (بازهٔ دلخواه
  با تاریخ پایان الزامی و حداکثر ۳۶۶ روز). مرزهای شمسی با `jdatetime` و
  `apps.jalali_utils` محاسبه و تاریخ‌ها میلادی ذخیره می‌شوند.
- برای هر وعده باید حداقل یک غذا ثبت شده باشد؛ در غیر این صورت `MealPlanError`
  با پیام فارسی برمی‌گردد و برنامه ساخته نمی‌شود.
- برای «بدون تکرار در طول هفته» (۲۱ وعدهٔ هفتگی = ۷ روز × ۳ وعده) به حداقل ۷ غذای
  مجزا برای هر وعده و ۲۱ غذای مجزا در مجموع نیاز است. اگر غذاها کمتر باشند یا
  فهرست وعده‌ها هم‌پوشانی زیادی داشته باشد، برنامه همچنان ساخته می‌شود اما
  سرویس هشدارهای `warnings` را برمی‌گرداند و در UI به‌صورت پیام هشدار نمایش
  داده می‌شود.
- تخصیص غذاها به خانه‌های هفته با تطابق دوبخشی (الگوریتم Kuhn) انجام می‌شود تا هر
  نام غذا در هر هفته فقط یک بار (حتی در وعده‌های مختلف) استفاده شود؛ خانه‌های
  غیرقابل‌تطابق با کم‌تکرارترین گزینهٔ همان وعده پر می‌شوند.
- بین هفته‌ها فهرست‌ها با `_rotate` می‌چرخند تا تنوع بیشتر شود و شام آخرین روز
  هفتهٔ قبل در وعده‌های اولین روز هفتهٔ بعد تکرار نشود (در صورت نیاز با جابه‌جایی
  هم‌وعدهٔ همان هفته یا غذای استفاده‌نشده).
- کل ساخت برنامه در یک `transaction.atomic()` انجام و وعده‌ها با `bulk_create`
  ذخیره می‌شوند. هر `MealPlanEntry` علاوه بر FK غذا، نام غذا را به‌صورت
  `food_name` (snapshot) نگه می‌دارد؛ اگر غذا بعداً حذف شود `food` به `NULL`
  می‌رود و نام snapshot باقی می‌ماند؛ اگر نام غذا تغییر کند `display_name` نام
  جدید را نشان می‌دهد.
- توابع کمکی: `period_range`، `week_start`، `jalali_month_range`،
  `jalali_season_range`، `matching_is_complete`، `plan_weeks`، `weeks_display`،
  `format_date_numeric`، `format_range` و `weekday_name` (نمایش تاریخ/روز هفته
  مطابق زبان فعال: شمسی با ارقام فارسی در فارسی، میلادی در انگلیسی).
- ویوها در `apps/tracking/meal_plan_views.py`: `MealPlanHomeView` (فرم‌ها + لیست
  برنامه‌های کاربر)، `MealPlanDetailView` (جدول هفتگی/روزانه با نمایش امروز و
  دکمهٔ چاپ)، `MealPlanDeleteView` (فقط مالک). همه نیازمند ورود هستند و رکورد
  کاربر دیگر ۴۰۴ می‌دهد.
- ادمین: `MealPlanFoodAdmin`، `MealPlanAdmin` و `MealPlanEntryAdmin` با نمایش
  تاریخ شمسی/بومی‌سازی‌شده ثبت شده‌اند.

### بیوریتم و مقایسه (سرویس، مدل و ویو)
منطق کامل در `apps/biorhythm/services.py` است و هیچ مقدار محاسبه‌شده‌ای در
دیتابیس ذخیره نمی‌شود:

- **چرخه‌ها**: اصلی شامل فیزیکی (۲۳ روز)، عاطفی (۲۸ روز) و ذهنی (۳۳ روز)؛ فرعی
  شامل معنوی (۵۳)، آگاهی (۴۸)، زیبایی‌شناسی (۴۳) و شهودی (۳۸)؛ به‌همراه کلید
  `average` که میانگین مقادیر لحظه‌ای سه چرخهٔ اصلی است.
- **فرمول**: برای هر تاریخ هدف، `days_since_birth = (target − birth_date).days` و
  مقدار برابر `sin(2π × days_since_birth / cycle_days) × 100` است (برای میانگین،
  میانگین مقادیر سه چرخهٔ اصلی). مقادیر در بازهٔ ۱۰۰−٪ تا ۱۰۰+٪ گرد می‌شوند.
- **تحلیل هر چرخه**: `cycle_day_info` روز چرخه، مقدار خام/گردشده، وضعیت
  (`positive`/`negative`/`critical`)، جهت موج (`ascending`/`descending`) و روز
  بحرانی (عبور از صفر) را می‌سازد؛ `present_cycle_info` نمایش فارسی/انگلیسی،
  درصد و برچسب وضعیت/جهت را اضافه می‌کند. `user_biorhythm_report` برای هر چرخه
  کارت، کمینه/بیشینه در بازهٔ انتخابی، تعداد و نزدیک‌ترین روز بحرانی، تحلیل کلی
  (میانگین، قوی‌ترین/ضعیف‌ترین چرخهٔ اصلی) و دادهٔ نمودار همهٔ چرخه‌ها را
  برمی‌گرداند.
- **بازه**: `PAST_DAYS=30` و `ALLOWED_FUTURE_DAYS=(30, 60, 90)`؛ پیش‌فرض
  `DEFAULT_FUTURE_DAYS=30` است. پس نمودار به‌طور پیش‌فرض ۶۱ روز (۳۰ روز گذشته
  تا ۳۰ روز آینده)، و با `future=60` یا `future=90` به‌ترتیب ۹۱ یا ۱۲۱ روز را
  پوشش می‌دهد. مقدار نامعتبر با `parse_future_days` به ۳۰ برمی‌گردد.
- **مقایسه**: `compare_biorhythms` مقدار امروز هر دو نفر را محاسبه می‌کند؛
  `diff = user_today − other_today`، شباهت بازه‌ای از میانگین قدرمطلق تفاوت‌ها
  (۱۰۰ − نصف میانگین)، و `phase_alignment` از کسینوس اختلاف فاز
  `(cos(Δt) + 1) / 2 × 100` به دست می‌آید. تحلیل هر چرخه شامل تفاوت، رابطه
  (`very_close`/`close`/`noticeable`/`large`/`opposite`)، فاز مخالف (نشانه‌های
  مخالف امروز) و راهنمای مقایسه است؛ نمودار مقایسه دو خط (شما و شخص مقابل) و
  میله‌های تفاوت را با دو محور (`y` برای درصد و `y1` برای تفاوت) نشان می‌دهد.
- **فرم و ذخیرهٔ مقایسه**: `ComparisonPersonForm` از `JalaliDateField` استفاده
  می‌کند؛ در فارسی تاریخ شمسی (با ارقام فارسی) و در انگلیسی تاریخ میلادی
  (`YYYY-MM-DD`) را می‌پذیرد. نام اختیاری است و تاریخ تولد آینده با پیام
  دوزبانه رد می‌شود. ویو `BiorhythmHomeView` (نیازمند ورود) با POST عملیات
  `save_comparison` (ساخت/به‌روزرسانی یک رکورد برای کاربر) و `delete_comparison`
  را انجام می‌دهد و پارامترهای `future`/`cycle` را در ریدایرکت حفظ می‌کند.
- **صفحه و نمودارها**: `templates/biorhythm/home.html` کارت‌های همهٔ چرخه‌ها،
  چک‌باکس روشن/خاموش هر چرخه و دکمه‌های «همه/فقط اصلی/فقط فیزیکی»، فرم و بخش
  مقایسه، راهنمای کامل و پرسش‌های متداول را رندر می‌کند.
  `static/js/biorhythm.js` نمودار کاربر (Chart.js محلی)، مخفی‌سازی هر چرخه با
  ذخیره در `localStorage`، نمودار مقایسه، ارسال خودکار فرم فیلتر هنگام تغییر
  انتخاب‌ها، هماهنگی رنگ نمودار با تم روشن/تیره و دکمه‌های چاپ/PDF
  (`window.print()`) را مدیریت می‌کند. همهٔ منابع نمودار محلی و بدون CDN هستند.
- **داشبورد**: `dashboard_biorhythm_data(user)` دادهٔ سه چرخهٔ اصلی را برای بازهٔ
  ±۳۰ روز یا پیام «تاریخ تولد ثبت کنید» برمی‌گرداند؛ کلید `biorhythm` در
  `/data.json` و context `DashboardHomeView` قرار دارد و در
  `templates/dashboard/home.html` با Chart.js رندر می‌شود.
- **ادمین**: `BiorhythmComparisonAdmin` با نمایش تاریخ شمسی/بومی‌سازی‌شده در
  `apps/biorhythm/admin.py` ثبت شده است.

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
| `/track/meal-plan/` | `tracking:meal_plan` | صفحهٔ اصلی برنامه غذایی: لیست غذاها، ساخت برنامه، لیست برنامه‌ها |
| `/track/meal-plan/<pk>/` | `tracking:meal_plan_detail` | نمایش جدول برنامه غذایی (فقط مالک) |
| `/track/meal-plan/<pk>/delete/` | `tracking:meal_plan_delete` | حذف برنامه غذایی (فقط مالک) |
| `/biorhythm/` | `biorhythm:home` | صفحهٔ مستقل بیوریتم: تحلیل چرخه‌ها، نمودار، چاپ/PDF و مقایسه با شخص دیگر؛ پارامترهای اختیاری `future=30\|60\|90` و `cycle=<key>` |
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
GeoLanguageMiddleware (تنظیم زبان از کشور IP در نبود کوکی دستی)
        ↓
LocaleMiddleware (انتخاب زبان از سشن/کوکی django_language)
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
| `geo.py` | تشخیص کشور از هدر CDN یا IP با جست‌وجوی دودویی روی بازه‌های آفلاین ایران + `GeoLanguageMiddleware` |
| `data/iran_ip_ranges.txt` | فهرست آفلاین بازه‌های IPv4 و IPv6 ایران (منبع: ipverse/country-ip-blocks، لایسنس CC0-1.0) |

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

### انتخاب خودکار زبان بر اساس کشور IP
اگر کاربر هنوز زبان را دستی انتخاب نکرده باشد (کوکی `django_language` وجود
نداشته یا مقدار معتبری نداشته باشد)، `GeoLanguageMiddleware` در
`apps/localization/geo.py` زبان را به‌صورت خودکار تعیین می‌کند:

- هدرهای کشور از CDN/پروکسی (`CF-IPCountry`، `X-Vercel-IP-Country`،
  `X-AppEngine-Country`، `X-Country-Code`، `X-Geo-Country`) در اولویت هستند؛
  کدهای نامشخص مثل `XX` نادیده گرفته می‌شوند.
- در نبود هدر معتبر، IP کاربر با فهرست **آفلاین** بازه‌های IP ایران در
  `apps/localization/data/iran_ip_ranges.txt` مقایسه می‌شود (IPv4 و IPv6؛
  جست‌وجوی دودویی روی بازه‌های ادغام‌شده).
- IP ایران → فارسی، IP غیرایران → انگلیسی؛ IPهای محلی/خصوصی/loopback/CGNAT و
  موارد نامشخص → فارسی (`GEO_LANGUAGE_DEFAULT`).
- استخراج IP با پشتیبانی از `CF-Connecting-IP`، `X-Real-IP`، اولین IP معتبر در
  `X-Forwarded-For` و سپس `REMOTE_ADDR`؛ آدرس‌های `IPv4-mapped IPv6` و IP:port
  نیز پشتیبانی می‌شوند.
- اگر کاربر زبان را از منوی 🌐 انتخاب کند، کوکی `django_language` معتبر است و
  انتخاب او حفظ می‌شود؛ تشخیص خودکار دیگر روی آن اثر نمی‌گذارد.
- این قابلیت به‌صورت پیش‌فرض فعال است (`GEO_LANGUAGE_ENABLED=1` در `.env`) و با
  `GEO_LANGUAGE_ENABLED=0` قابل غیرفعال‌سازی است. هیچ درخواست شبکه‌ای برای تشخیص
  کشور ارسال نمی‌شود.
- پکیج/وابستگی جدیدی اضافه نشده و تشخیص با ماژول استاندارد `ipaddress` انجام
  می‌شود؛ فهرست بازه‌ها یک بار در هر پروسه بارگذاری و کش (`lru_cache`) می‌شود.

### تست‌های دوزبانه
`apps/localization/tests/test_i18n.py` موارد زیر را بررسی می‌کند:
حذف کامل ثبت‌نام، شمسی بودن تاریخ در فارسی، میلادی بودن آن در انگلیسی، ترجمهٔ
داشبورد، تغییر برگشتی زبان، فرم‌های میلادی در انگلیسی، فرمان `create_admin` و
۱۰ تست تشخیص خودکار زبان (IP ایران/خارجی IPv4 و IPv6، IP خصوصی، اولویت هدر
کشور، `X-Forwarded-For`، حفظ انتخاب دستی و غیرفعال‌سازی با تنظیمات).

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
  - `today_meal_plan(user, day)` خلاصهٔ برنامهٔ غذایی امروز برای کارت داشبورد:
    برنامهٔ فعال (بازه‌ای که امروز را پوشش می‌دهد، جدیدترین در صورت وجود چند
    برنامه) یا در نبود آن آخرین برنامهٔ ساخته‌شده، به‌همراه وعده‌های امروز
    (صبحانه/ناهار/شام) و وضعیت `has_active` / `has_plan`.
  - برچسب‌ها و واحدها با `tr()` و اعداد با `local_number()` ساخته می‌شوند.
- `apps/dashboard/views.py`: `DashboardHomeView` (شامل `meal_plan` و `biorhythm`
  در context)، `ChartDataView` (`/data.json` که `dashboard_chart_data` کلید
  `biorhythm` را اضافه می‌کند)، `OfflineView`، `service_worker`.
- `templates/dashboard/home.html`: کارت‌ها + ۶ نمودار Chart.js حوزه‌های سلامت +
  کارت نمودار بیوریتم (سه چرخهٔ اصلی، بازهٔ ±۳۰ روز، لینک «تحلیل کامل و مقایسه»
  و پیام راهنما برای کاربر بدون تاریخ تولد) + کارت «برنامه
  غذایی امروز» با سه حالت: وعده‌های امروز از برنامهٔ فعال، نمایش آخرین برنامه
  با پیام «برنامه‌ای برای امروز ندارید» در صورت نبود برنامهٔ فعال، و حالت خالی
  با دکمهٔ «ساخت برنامه غذایی». دکمه‌های «مشاهده برنامه» و «همهٔ برنامه‌ها» به
  صفحهٔ برنامهٔ غذایی لینک می‌دهند. برچسب‌های JS با `{{ "…"|tr|escapejs }}`
  ترجمه می‌شوند.
- دکمه‌های سریع داشبورد (💧 ثبت آب، 🍲 ثبت غذا، 🏃 ثبت ورزش، 💊 ثبت دارو،
  🍽️ برنامه غذایی) و لینک «🗂️ همهٔ برنامه‌ها» همگی از کلاس یکدست و بدون کادر
  `btn-brand` استفاده می‌کنند؛ کارت «دارو و مکمل امروز» فقط آمار امروز را نشان
  می‌دهد و دکمهٔ ثبت ندارد (ثبت از دکمهٔ سریع بالای داشبورد انجام می‌شود).
  دکمه‌های حذف با `.btn-outline-danger` متمایز می‌مانند.
- چیدمان کارت بیوریتم داشبورد: بوم نمودار دقیقاً داخل محفظهٔ اختصاصی ۳۰۰ پیکسلی
  (`.dashboard-biorhythm-canvas`) قرار می‌گیرد و سرریز ندارد؛ بنابراین راهنمای
  پایین نمودار (فیزیکی/عاطفی/ذهنی) داخل کارت می‌ماند و ردیف نمودارهای پایین با
  همان فاصلهٔ استاندارد ۱rem بقیهٔ بخش‌های داشبورد نمایش داده می‌شود.
- یکدست‌سازی رابط کاربری: همهٔ دکمه‌های صفحه (از جمله کنترل‌های چاپ و دکمه‌های
  آمادهٔ `/biorhythm/`، دکمهٔ «ثبت‌های غذا» در `/track/meal-plan/`، و PDF/ویرایش
  تاریخ تولد) ظاهر بدون کادر و آیکن‌دار `btn-brand` دارند. منوی اصلی بالا
  (`.app-header`) هنگام اسکرول در همهٔ صفحات **چسبان** است و کنترل شناور ↑/↓
  (`.scroll-fab` در `templates/base.html` و منطق در `static/js/app.js`) با یک
  کلیک به بالا یا پایین صفحه می‌رود؛ در صفحات کوتاه و چاپ مخفی است. همهٔ
  دارایی‌ها محلی‌اند (بدون CDN).
- صفحهٔ تأیید حذف (`templates/tracking/object_delete.html`) از کادر `.confirm-box`
  با متغیرهای CSS تم (`--tile-soft`، `--ink`، `--line`) استفاده می‌کند؛ بنابراین
  در حالت تیره خوانا است و مشکل کادر روشن `bg-light` رفع شده است.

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
- Service Worker پوستهٔ اپ (CSS/JS/فونت/vendors از جمله
  `static/js/biorhythm.js`) را precache می‌کند؛ صفحات network-first با fallback
  کش‌شده و `/offline/` برای حالت بدون شبکه. کش با `CACHE_VERSION` در
  `static/sw.js` نسخه‌بندی می‌شود.
- هیچ URL خارجی (CDN) در قالب‌ها/JS/CSS نیست؛ فقط هدر لایسنس فایل‌های vendor.
- نصب آفلاین: همهٔ wheelها در `wheels/` و همهٔ assetها در `static/vendor/`.

### نصب روی گوشی
صفحه را در مرورگر باز کنید → منوی مرورگر → «افزودن به صفحهٔ اصلی».

---

## ۱۴) تست‌ها

```bash
.venv/bin/python manage.py test
```

پوشش (مجموع **۲۷۸ تست**): محاسبات مدل، جداسازی داده، CRUD و فرم‌ست غذا،
برنامهٔ غذایی (۲۶ تست: محاسبات مرزهای شمسی هفته/ماه/فصل، عدم تکرار غذا در هفته،
چرخش و مرز هفته‌ها، هشدارهای کمبود غذا، snapshot پس از حذف غذا، فرم‌ها، ویوها،
دسترسی مالکانه و صفحهٔ حذف سازگار با تم تیره)، **بیوریتم (۶۲ تست: فرمول و
طول چرخه‌ها، میانگین سه چرخهٔ اصلی، بازه‌های ۳۰/۶۰/۹۰ روز و fallback،
کمینه/بیشینه و روزهای بحرانی، مقایسه/شباهت/هم‌فازی/فاز مخالف، فرم و مدل
مقایسه، ذخیره/ویرایش/حذف و ماندگاری پس از خروج و ورود، جداسازی کاربران،
دوزبانه بودن صفحه/خطاها و کارت داشبورد)**، سرویس‌های داشبورد و نمره، کارت
برنامهٔ غذایی امروز داشبورد (برنامهٔ فعال، آخرین برنامه، جداسازی کاربران و نبود
دکمهٔ ثبت دارو در کارت دارو)، JSON، فیلتر/CSV/HTMX/صفحه‌بندی گزارش، احراز هویت،
تبدیل رفت‌وبرگشت تاریخ شمسی، دوزبانه بودن و حذف ثبت‌نام، انتخاب خودکار زبان از
IP، و فرمان `create_admin`.

اجرای فقط تست‌های دوزبانه:

```bash
.venv/bin/python manage.py test apps.localization
```

اجرای فقط تست‌های برنامهٔ غذایی:

```bash
.venv/bin/python manage.py test apps.tracking.tests.test_meal_plan
```

اجرای فقط تست‌های بیوریتم، مقایسه و یکپارچگی داشبورد:

```bash
.venv/bin/python manage.py test apps.biorhythm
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
| قواعد برنامهٔ غذایی را عوض کنم | `apps/tracking/meal_plan_service.py` (`MIN_FOODS_PER_MEAL`، `MIN_UNIQUE_FOODS`، `MAX_PLAN_DAYS`، الگوریتم تخصیص) |
| طول چرخه‌ها/بازهٔ بیوریتم را عوض کنم | `apps/biorhythm/services.py` (`CYCLE_DEFINITIONS`، `PAST_DAYS`، `ALLOWED_FUTURE_DAYS`، `DEFAULT_FUTURE_DAYS`)؛ متن‌های راهنما با `tr()` و کلیدهای `EN` |
| ظاهر/تعامل نمودارهای بیوریتم را عوض کنم | `static/js/biorhythm.js` و `static/css/app.css` (بخش بیوریتم؛ بدون CDN) |
| فهرست بازه‌های IP ایران را به‌روز کنم | `apps/localization/data/iran_ip_ranges.txt` (یک CIDR در هر خط؛ IPv4 و IPv6) |
| انتخاب خودکار زبان را خاموش/روشن کنم | `.env` → `GEO_LANGUAGE_ENABLED=0` یا `1` |
| کل پروژه را از GitHub به‌روز کنم | `./update.sh` (پشتیبان در `backups/`، بدون حذف داده‌ها) |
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
| زبان خودکار با IP کشور مطابق انتظار نیست | بررسی کنید `GEO_LANGUAGE_ENABLED=1` باشد؛ پشت پروکسی/CDN هدر `CF-IPCountry` یا `X-Forwarded-For`/`X-Real-IP` را درست بفرستید؛ IPهای خصوصی/محلی طبق پیش‌فرض فارسی می‌شوند |
| برنامهٔ غذایی تکرار دارد | هر وعده حداقل ۷ غذای مجزا و مجموعاً ۲۱ غذای مجزا لازم دارد؛ هشدارهای بالای فرم را بخوانید |
| صفحهٔ بیوریتم می‌گوید تاریخ تولد ثبت نشده | تاریخ تولد را از «پروفایل» ذخیره کنید؛ محاسبات از همان `Profile.birth_date` انجام می‌شود |
| تاریخ تولد شخص مقایسه ذخیره نمی‌شود | در فارسی تاریخ شمسی (مثل `۱۳۷۰/۰۱/۰۱`) و در انگلیسی میلادی (`YYYY-MM-DD`) وارد کنید؛ تاریخ آینده رد می‌شود |
| نمودار بیوریتم/مقایسه نمایش داده نمی‌شود | `./restart.sh` را اجرا کنید تا `static/js/biorhythm.js` و استایل‌ها collect شوند؛ کش PWA را هم یک‌بار تازه کنید |
| `update.sh` خطای دریافت از GitHub می‌دهد | اتصال اینترنت/دسترسی به `github.com` را بررسی کنید و دوباره `./update.sh` را اجرا کنید؛ داده‌ها و پشتیبان `backups/` دست‌نخورده‌اند |
| `admin` وارد نمی‌شود | `python manage.py create_admin --reset` |

---

## ۱۷) امنیت در تولید

- `DJANGO_DEBUG=0` و `DJANGO_SECRET_KEY` تصادفی.
- `DJANGO_ALLOWED_HOSTS` را به دامنه/آی‌پی واقعی محدود کنید.
- در صورت HTTPS: `SECURE_SSL_REDIRECT=1`، `SESSION_COOKIE_SECURE=1`،
  `CSRF_COOKIE_SECURE=1` و در صورت نیاز HSTS.
- پیش از انتشار: `.venv/bin/python manage.py check --deploy`.
- گذرواژهٔ پیش‌فرض `admin+123` را فوراً تغییر دهید.

---

## ۱۸) تغییرات اخیر (Changelog)

- **تکمیل داشبورد**: حذف دکمه و آیکن «💊 ثبت دارو» از کارت «دارو و مکمل امروز»
  (دکمهٔ سریع ثبت دارو در بالای داشبورد باقی است). اصلاح نمودار بیوریتم داشبورد
  تا راهنمای پایین آن (فیزیکی/عاطفی/ذهنی) داخل کارت بماند و روی نمودار وزن/BMI و
  آب نیفتد، و هماهنگ‌سازی فاصلهٔ بالای ردیف نمودارها با بقیهٔ داشبورد.
- **رابط کاربری و کنترل‌های یکدست**: تعریف کلاس `.btn-brand` که قبلاً در CSS
  وجود نداشت در `static/css/app.css` (بدون کادر، هماهنگ با تم روشن/تیره و
  آیکن‌دار) و یکدست‌سازی همهٔ دکمه‌های صفحات با ظاهر «ثبت آب» داشبورد — شامل
  «ثبت‌های غذا» در `/track/meal-plan/`، چاپ در `/track/meal-plan/<id>/`،
  چاپ/PDF/ویرایش تاریخ تولد و دکمه‌های آمادهٔ `/biorhythm/`، گزارش‌ها، پروفایل،
  فرم‌ها و لیست‌ها. افزودن دکمهٔ سریع «💊 ثبت دارو» و آیکن «🗂️ همهٔ برنامه‌ها» به
  داشبورد، چسبان شدن منوی اصلی بالا و افزودن کنترل شناور ↑/↓ محلی
  (`.scroll-fab`، `static/js/app.js`، مخفی در چاپ) با برچسب‌های فارسی/انگلیسی.
  نسخهٔ کش `static/sw.js` و ترجمه‌ها به‌روز شدند.
- **رفع مشکل دسترسی از آدرس سرور**: افزودن `hc_env_value`، `hc_set_env_value`،
  `hc_normalize_app_host` و `hc_open_firewall_port` به `deployment/service_utils.sh`؛
  `install.sh` (با پشتیبانی از `--no-start`) و `deployment/install_systemd.sh`
  مقدار حلقه‌ای `APP_HOST` را به `0.0.0.0` اصلاح می‌کنند، پورت را در
  `ufw`/`firewalld` باز می‌کنند و `install.sh` در پایان سرویس را اجرا می‌کند.
  `start.sh`، `update.sh` و `restart.sh` هم `APP_HOST` را اصلاح می‌کنند؛
  `deployment/access_info.sh` آدرس bind و راهنمای فایروال/`ALLOWED_HOSTS` را چاپ
  می‌کند. `README.md` به انگلیسی بازنویسی و همهٔ اسکریپت‌ها/مستندات یکدست شدند.
- **بیوریتم پیشرفته**: افزودن اپ `apps.biorhythm` با مدل
  `BiorhythmComparison` و مایگریشن `0001_initial`، فرم دوزبانه، سرویس تحلیل
  چرخه‌های اصلی/فرعی/میانگین، کمینه/بیشینه/روزهای بحرانی، مقایسه و نمودار
  تفاوت، ویو `BiorhythmHomeView` و صفحهٔ مستقل `/biorhythm/` با چاپ/PDF؛
  افزودن کارت نمودار بیوریتم به داشبورد و کلید `biorhythm` به `/data.json`؛
  افزودن `static/js/biorhythm.js` محلی، استایل‌های تم روشن/تیره/چاپ،
  precache در `sw.js` و کلیدهای انگلیسی صفحه/خطاها/تحلیل‌ها. همهٔ داده‌های
  مقایسه فقط برای کاربر خودش ذخیره و پس از خروج/ورود حفظ می‌شود.
- **برنامه غذایی**: افزودن مدل‌های `MealPlanFood`، `MealPlan` و `MealPlanEntry`
  (مایگریشن `tracking.0002`)، سرویس `apps/tracking/meal_plan_service.py`،
  ویوها/URLها/فرم‌ها/ادمین/قالب‌ها و تست‌ها؛ برنامهٔ هفتگی، ماه شمسی، فصلی و
  بازهٔ دلخواه با عدم تکرار غذا در هفته، چرخش تنوع بین هفته‌ها، جلوگیری از تکرار
  شام آخر هفته قبل در روز اول هفته بعد و هشدارهای کمبود غذا.
- **کارت داشبورد**: نمایش وعده‌های امروز از برنامهٔ غذایی فعال (یا آخرین برنامه
  و حالت خالی) با لینک مشاهده/ساخت/همهٔ برنامه‌ها؛ یکدست‌سازی دکمه‌های سریع
  داشبورد با `btn-brand`.
- **اصلاح حالت تیره**: کادر تأیید حذف با کلاس `.confirm-box` و متغیرهای تم
  جایگزین `bg-light` شد.
- **انتخاب خودکار زبان از IP**: افزودن `GeoLanguageMiddleware`، ماژول
  `apps/localization/geo.py`، فهرست آفلاین `data/iran_ip_ranges.txt`، تنظیم
  `GEO_LANGUAGE_ENABLED` و ۱۰ تست جدید؛ حفظ کامل انتخاب دستی زبان از منوی 🌐 و
  عدم ارسال هیچ درخواست شبکه‌ای.
- **اسکریپت به‌روزرسانی**: افزودن `update.sh` برای دریافت آخرین کد از
  `github.com/HadiJad/health-companion` با پشتیبان‌گیری از `.env` و `db.sqlite3`،
  حفظ کامل داده‌ها و `git stash` برای تغییرات محلی، سپس به‌روزرسانی وابستگی‌ها،
  مایگریشن، استاتیک و ری‌استارت سرویس؛ افزودن `backups/` به `.gitignore` و
  به‌روزرسانی `install.sh` و مستندات.
- **ترجمه‌ها/مستندات**: افزودن کلیدهای انگلیسی برنامهٔ غذایی و داشبورد به
  `translations.py` و به‌روزرسانی مستندات فارسی و انگلیسی و README.
- **تست‌ها**: مجموعاً ۲۷۸ تست موفق (قبلاً ۲۱۵ تست در زمان بیوریتم؛ ۶۲ تست جدید برای بیوریتم،
  مقایسه، دوزبانه بودن و یکپارچگی داشبورد).
