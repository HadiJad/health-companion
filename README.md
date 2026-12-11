# سلامت یار (Health Companion) 🫀 — health-companion

ردیاب جامع شخصی سلامت، **کاملاً آفلاین** و **دو‌زبانه (فارسی/انگلیسی)**.
ثبت روزانهٔ وزن، آب، غذا، ورزش، خواب، دارو/مکمل و استرس — همراه داشبورد
نموداری، «نمرهٔ سلامت» و گزارش‌های فیلترشدنی با خروجی CSV.

> **مستندات کامل**: [فارسی](docs/fa.md) · [English](docs/en.md)

---

## امکانات

- **دو‌زبانهٔ واقعی**: فارسی (RTL، تقویم شمسی) و انگلیسی (LTR، تقویم میلادی)
  با تغییر کل رابط، اعداد و تاریخ‌ها از یک منوی 🌐.
- **انتخاب‌گر تاریخ/ساعت** با تقویم ماه و صفحهٔ ساعتِ عقربه‌ای (سبک HandyControl)،
  هماهنگ با تم روشن/تیره و با ارقام فارسی در حالت فارسی.
- **ساعت و تاریخ زنده** در سربرگ همهٔ صفحات.
- **بدون ثبت‌نام عمومی** — حساب‌ها فقط توسط مدیر ساخته می‌شوند.
- **۷ حوزهٔ ثبت** + کتابخانهٔ مواد غذایی + فرم‌ست غذا.
- **داشبورد** با ۶ نمودار Chart.js و حلقهٔ نمرهٔ سلامت ۰–۱۰۰.
- **گزارش‌ها** با فیلتر HTMX (بدون رفرش)، صفحه‌بندی و CSV سازگار با اکسل.
- **PWA آفلاین**: نصب روی موبایل/دسکتاپ و باز شدن بدون شبکه.
- **نصب آفلاین**: همهٔ بسته‌ها در `wheels/` و همهٔ assetها در `static/vendor/`.

---

## نصب سریع (آفلاین)

پیش‌نیاز: Python 3.11+ و ماژول `venv` (روی Debian/Ubuntu: `python3-venv`).

```bash
bash install.sh
./start.sh
```

سپس: <http://127.0.0.1:8001/>

- کاربر مدیر پیش‌فرض: **`admin`** — گذرواژه: **`admin+123`**
  (پس از اولین ورود تغییر دهید).
- اجرا/توقف: `./start.sh` · `./stop.sh` · `./restart.sh`
- `stop.sh`/`restart.sh` هر نمونهٔ قدیمی یا جاماندهٔ gunicorn را که هنوز پورت را
  گرفته باشد متوقف می‌کنند (جلوگیری از خطای `Server Error (500)` بعد از تغییر
  نام/جابه‌جایی پوشه). `start.sh` پاسخ HTTP را هم بررسی می‌کند.
- تنظیم پورت/میزبان/دیتابیس: فایل `.env`
- لاگ‌ها: `logs/` — PID: `run/gunicorn.pid`
- پس از نصب/اجرا، **آی‌پی شبکه/VPS، پورت، کاربر و گذرواژهٔ مدیر** چاپ می‌شود.

### اجرا روی شبکهٔ محلی (LAN) و سرور VPS

پروژه روی `0.0.0.0:8001` گوش می‌دهد؛ برای دسترسی از دستگاه‌های دیگر فقط پورت را
در فایروال باز کنید:

```bash
sudo ufw allow 8001/tcp     # Ubuntu/Debian (در صورت فعال بودن فایروال)
```

سپس:

- LAN: `http://<LAN-IP>:8001/`
- VPS: `http://<SERVER-PUBLIC-IP>:8001/`

مقدار پیش‌فرض `DJANGO_ALLOWED_HOSTS=*` است و از خطای `Bad Request (400)` جلوگیری
می‌کند. اگر دامنه/آی‌پی مشخصی دارید، می‌توانید `*` را با فهرست آن‌ها در `.env`
جایگزین کنید (آی‌پی‌های محلی سرور خودکار اضافه می‌شوند) و سپس `./restart.sh`
را اجرا کنید.

شخصی‌سازی حساب مدیر هنگام نصب:

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD='admin+123' bash install.sh
```

---

## اجرای توسعه (اختیاری)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --no-index --find-links=wheels -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo          # ۳۰ روز داده نمونه برای demo/demo1234
python manage.py runserver
```

---

## دستورات پرکاربرد

| دستور | کار |
|---|---|
| `bash install.sh` | نصب کامل آفلاین + ساخت مدیر `admin` |
| `./start.sh` / `./stop.sh` / `./restart.sh` | مدیریت سرویس gunicorn (`restart.sh` استاتیک‌ها را هم دوباره جمع می‌کند) |
| `bash uninstall.sh` | حذف کامل پروژه (با تأیید) |
| `bash uninstall.sh --keep-data` | پشتیبان‌گیری از دیتابیس/مدیا و سپس حذف کامل |
| `bash uninstall.sh --yes` | حذف کامل بدون پرسش تأیید |
| `python manage.py create_admin` | ساخت/اطمینان از حساب مدیر |
| `python manage.py create_admin --reset` | بازنشانی گذرواژهٔ مدیر |
| `python manage.py seed_demo` | دادهٔ نمونه (`--fresh` برای بازسازی) |
| `python manage.py test` | اجرای همهٔ تست‌ها |
| `python manage.py check --deploy` | بررسی امنیت پیش از انتشار |

---

## پشتهٔ فناوری

Python 3.11+ · Django 5.2 LTS · SQLite (توسعه) / PostgreSQL (تولید با
`DATABASE_URL`) · django-filter · django-environ · jdatetime · WhiteNoise ·
Bootstrap 5 (RTL + LTR) · Chart.js · HTMX — همهٔ وابستگی‌های فرانت **محلی**.

---

## ساختار کوتاه

```
config/        تنظیمات و مسیرها
apps/
  accounts/    ورود/خروج، پروفایل، create_admin
  tracking/    ۱۰ مدل + CRUD + فرم‌ها + seed_demo
  dashboard/   آمار، نمرهٔ سلامت، JSON، sw.js
  reports/     فیلترها، ستون‌ها، CSV/HTML/HTMX
  localization/ لایهٔ دو‌زبانه (ترجمه، تاریخ، ارقام، middleware)
templates/     قالب‌ها
static/        CSS/JS/فونت/vendors + PWA
docs/          مستندات فارسی و انگلیسی
install.sh · start.sh · stop.sh · restart.sh · uninstall.sh
wheels/        بسته‌های آفلاین pip
```

---

## حذف کامل پروژه

```bash
bash uninstall.sh              # با پرسش تأیید
bash uninstall.sh --keep-data  # پشتیبان‌گیری از db.sqlite3، media/ و .env در پوشهٔ خانه، سپس حذف
bash uninstall.sh --yes        # بدون پرسش تأیید
```

این اسکریپت سرویس gunicorn و سرویس systemd (در صورت وجود) را متوقف و حذف
می‌کند و سپس کل پوشهٔ پروژه — شامل `.venv`، دیتابیس، مدیا، لاگ‌ها، فایل‌های
استاتیک و کد — را پاک می‌کند. بدون `--keep-data` همهٔ داده‌ها برای همیشه حذف
می‌شوند.

---

## استقرار تولید

```bash
bash install.sh          # با DJANGO_SETTINGS_MODULE=config.settings.prod
./start.sh
```

یا به‌عنوان سرویس systemd:

```bash
sudo bash deployment/install_systemd.sh
```

جزئیات امنیت، متغیرهای محیطی و نگهداری در [docs/fa.md](docs/fa.md)
(و [docs/en.md](docs/en.md)) آمده است.
