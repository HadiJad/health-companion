# Health Companion — Complete Documentation (English)

> This is the full reference for the project: installation, running, code
> structure, every module, the bilingual system, Jalali/Gregorian dates,
> offline behavior, tests, and maintenance. Persian version:
> [`docs/fa.md`](fa.md).

---

## 1) What is Health Companion?

Health Companion is a **fully offline** web application for tracking personal health
every day. It covers seven domains: weight, water, food, exercise, sleep,
medication/supplements, and stress — plus a chart dashboard, a daily "health
score", and filterable reports with CSV export.

Highlights:

- **Bilingual**: Persian (RTL, Jalali calendar) and English (LTR, Gregorian calendar).
- **Automatic language from IP country**: Iranian IP → Persian, non-Iranian IP →
  English (fully offline, while preserving a manual 🌐 choice).
- **Smart meal planner**: save favorite foods per breakfast/lunch/dinner and build
  weekly, Jalali-monthly, seasonal or custom-range plans with no repeated dish
  within a week and rotation between weeks.
- **Date/time picker** combining a month calendar with an analogue clock dial
  (HandyControl style), matching light/dark themes and using Persian digits in
  Persian mode.
- **Live clock and date** in the header of every page.
- **No public sign-up**: accounts are created only by an administrator.
- **No internet required**: every library and font is local; installation uses `wheels/`.
- **PWA**: installable on phone/desktop and opens even without a network after the first visit.

---

## 2) Requirements

| Item | Minimum | Notes |
|---|---|---|
| Python | 3.11 (tested on 3.14) | `python3 --version` |
| venv module | — | Debian/Ubuntu: `sudo apt install python3-venv` |
| OS | Linux/macOS | scripts are bash |
| Internet | **not required** | all packages are in `wheels/` |

---

## 3) Install, run, stop

### 3.1 Install (fully offline)

```bash
cd /path/to/health-companion
bash install.sh
```

`install.sh` performs:

1. Python/venv checks.
2. Creates `.venv` (if missing) and installs packages from `wheels/` with
   `pip install --no-index --find-links=wheels -r requirements.txt`.
3. Creates `.env` from `.env.example`, generates a random `DJANGO_SECRET_KEY`,
   and guarantees `DJANGO_ALLOWED_HOSTS=*` so a LAN or VPS install never fails
   with `Bad Request (400)`.
4. Runs `migrate` and `collectstatic` (all assets are local).
5. Creates the default administrator `admin` with password `admin+123`.
6. Makes `start.sh` / `stop.sh` / `restart.sh` / `update.sh` / `uninstall.sh` executable.

When it finishes, the installer prints the local URL, the LAN/VPS IP, the port,
and the administrator username/password.

Customize the administrator:

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD='admin+123' bash install.sh
```

> **Security note**: after the first login, change the `admin` password via
> "Profile → Change password" or:
>
> ```bash
> .venv/bin/python manage.py changepassword admin
> ```

### 3.2 Run / stop / restart

```bash
./start.sh      # start gunicorn in the background; writes run/gunicorn.pid
./stop.sh       # graceful SIGTERM, then SIGKILL if needed
./restart.sh    # stop + collectstatic + start
./update.sh     # pull latest code from GitHub + migrate/collectstatic + restart (keeps data)
```

- `restart.sh` refreshes static files with `collectstatic --noinput` before
  starting, so new CSS/JS files (such as `datetime-picker.css`) never cause a
  500 error.

- `stop.sh` (and therefore `restart.sh`) also stops **stale gunicorn
  instances** that still hold `APP_PORT` — for example an old copy left behind
  after the project directory was renamed or moved. Without this, the new
  instance cannot bind and the old one keeps serving `Server Error (500)`.
  `start.sh` now verifies the HTTP response and fails loudly instead of
  printing a false `[ok]`.

- If the port is held by an unrelated program, the scripts stop with a clear
  error instead of killing it; change `APP_PORT` in `.env` or free the port.

- Default URL: `http://127.0.0.1:8001/` (binds `0.0.0.0:8001`).
- After starting, `start.sh` prints the LAN/VPS IP, the port, and admin credentials.
- PID: `run/gunicorn.pid` — logs: `logs/access.log`, `logs/error.log`.
- Configure in `.env`:

```ini
APP_HOST=0.0.0.0
APP_PORT=8001
GUNICORN_WORKERS=3
GUNICORN_TIMEOUT=120
```

### 3.3 Development (optional)

```bash
source .venv/bin/activate
python manage.py migrate
python manage.py seed_demo       # 30 days of demo data for demo/demo1234
python manage.py runserver
```

### 3.4 systemd service (optional)

```bash
sudo bash deployment/install_systemd.sh
systemctl status health-companion.service
journalctl -u health-companion.service -f
```

### 3.5 Uninstall (remove everything)

```bash
bash uninstall.sh              # asks for confirmation
bash uninstall.sh --keep-data  # back up db.sqlite3, media/ and .env, then remove
bash uninstall.sh --yes        # no confirmation (automation)
```

`uninstall.sh` stops gunicorn, disables and removes the systemd unit (when it
has enough privileges), optionally backs up user data to a folder in the home
directory, and then deletes the entire project directory — including `.venv`,
database, media, logs, static files and source code. Without `--keep-data`,
all data is deleted permanently.

### 3.6 Running on a LAN and on a VPS

The project already binds to `0.0.0.0`; you only need to open the port in the
firewall:

```bash
bash install.sh
./start.sh

# If a firewall is enabled (Ubuntu/Debian):
sudo ufw allow 8001/tcp
```

Then open it from another device on the LAN:

```
http://<LAN-IP>:8001/
```

or from the internet on a VPS:

```
http://<SERVER-PUBLIC-IP>:8001/
```

Both `install.sh` and `start.sh` detect the LAN and public IP addresses and
print them together with the port, the `admin` user and the `admin+123`
password.

**Fixing `Bad Request (400)`**: this error means the requested host is not in
`DJANGO_ALLOWED_HOSTS`. The default is `*`, so `.env` should keep that value:

```bash
grep '^DJANGO_ALLOWED_HOSTS=' .env
# Expected output: DJANGO_ALLOWED_HOSTS=*
./restart.sh
```

For tighter security you can replace `*` with an explicit list of domains/IPs;
the server's own LAN addresses are added automatically. When using systemd,
`deployment/install_systemd.sh` forwards the value from `.env` to the service.

### 3.7 Updating an existing installation

Updating the whole project is a single command:

```bash
./update.sh                   # or: bash update.sh
```

`update.sh` performs these steps in order:

1. Stops the running service (or `systemctl stop` when an active systemd unit
   can be controlled).
2. Backs up `.env` and `db.sqlite3` (if present) under
   `backups/update-YYYYMMDD-HHMMSS/`.
3. Fetches the latest `main` branch from
   `https://github.com/HadiJad/health-companion.git`. If the directory is not a
   git checkout yet, it initializes the repository with that remote. Only tracked
   source files are replaced and **`git clean` is never run**.
4. If tracked local source changes exist, they are saved in `git stash` first and
   re-applied after the update when possible (on conflict, the clean updated tree
   is kept and the changes stay safely in stash).
5. Updates Python packages from `wheels/` (offline; falls back to online if
   wheels are missing), then runs `migrate --noinput`, `collectstatic --noinput`
   and `manage.py check`.
6. Restarts the service with `restart.sh` (or `systemctl restart` in systemd
   mode) and prints access information.

**User data is never deleted**: `.env`, `db.sqlite3`, `media/`, `logs/`, `run/`
and `.venv/` are preserved; migrations only apply new schema/data changes and no
flush/reset command is run.

`update.sh` options:

```bash
./update.sh --no-restart       # update code/migrations/static without starting the service
./update.sh --branch main      # choose branch (default: main)
./update.sh --repo URL         # choose repository (default: HadiJad/health-companion)
./update.sh --help             # show help
```

Environment variables are also supported:
`UPDATE_BRANCH=main UPDATE_REPO_URL=... ./update.sh`.

> Only fetching code from GitHub needs internet access; running the application
> itself remains fully offline. The manual alternative below still works when
> there are no local source changes:
>
> ```bash
> git pull
> ./restart.sh
> ```

Additional notes:

- `restart.sh` collects static files automatically; running `collectstatic`
  by hand is not required.
- If the site still shows `Server Error (500)` after an update, an old
  instance is probably still bound to the port. `./stop.sh` now removes it;
  run `./restart.sh` again.
- If models changed, `update.sh` runs `migrate` automatically (this applies
  migration `0002_mealplan_mealplanfood_mealplanentry_and_more` for meal plans).
  Manual command: `.venv/bin/python manage.py migrate`.
- To use automatic language selection, keep `GEO_LANGUAGE_ENABLED=1` in `.env`
  (or set it to `0` to disable) and run `./restart.sh`. This feature needs no
  package or online service.
- With systemd: if `update.sh` has non-interactive sudo access it runs
  `systemctl stop/restart health-companion.service` itself; otherwise run
  `sudo systemctl restart health-companion.service` after the update (the unit
  runs `migrate` and `collectstatic` on every start).
- The PWA cache is refreshed through `CACHE_VERSION` in `static/sw.js`;
  reload the page once in the browser.

---

## 4) Project structure

```
health/
├── manage.py
├── install.sh · start.sh · stop.sh · restart.sh · update.sh · uninstall.sh
├── .env.example · requirements.txt · wheels/
├── config/
│   ├── settings/{base,dev,prod}.py   # base / dev / production
│   ├── urls.py                       # root URLs + language endpoint
│   ├── wsgi.py / asgi.py
├── apps/
│   ├── accounts/     # login/logout, password, profile, admin creation
│   ├── tracking/     # 13 data models + CRUD + forms + meal planner + seed_demo
│   ├── dashboard/    # summary/score services, today's meal-plan card, JSON, sw.js
│   ├── reports/      # filters, report columns, CSV/HTML/HTMX
│   ├── localization/ # bilingual layer (translations, dates, digits, middleware, geo.py + Iran IP data)
│   ├── jalali_utils.py       # Jalali convert/parse/format
│   ├── jalali_form_fields.py # date form fields
│   └── jalali_admin.py       # Jalali date widget for admin
├── templates/        # HTML templates
├── static/           # local CSS/JS/fonts/vendors + PWA
├── media/            # uploads
├── docs/             # this documentation (fa.md, en.md)
└── deployment/       # systemd installer + access-info helper
```

New meal-plan paths: `apps/tracking/meal_plan_service.py` (generation logic),
`apps/tracking/meal_plan_views.py` (views), templates
`templates/tracking/meal_plan_home.html` and `meal_plan_detail.html`, and migration
`apps/tracking/migrations/0002_mealplan_mealplanfood_mealplanentry_and_more.py`.
The offline geo data lives in `apps/localization/data/iran_ip_ranges.txt`.

---

## 5) Settings (`config/settings/`)

### `base.py`
- `BASE_DIR`, `.env` loading via `django-environ`.
- `INSTALLED_APPS`: Django apps + `django_filters` + the four project apps.
- `MIDDLEWARE`: order matters — `SessionMiddleware`, then
  `apps.localization.geo.GeoLanguageMiddleware` (automatic language from IP country
  when no manual choice exists), then `LocaleMiddleware`, then
  `apps.localization.middleware.LocalizationMiddleware` (automatic HTML translation
  in English). `GeoLanguageMiddleware` must run **before** `LocaleMiddleware`, and
  `LocalizationMiddleware` must run **after** `LocaleMiddleware`.
- `TEMPLATES`: includes `django.template.context_processors.i18n` and
  `apps.localization.context_processors.app_globals` (today's date/clock).
- Database: from `DATABASE_URL` (SQLite by default; PostgreSQL with the same variable).
- i18n: `LANGUAGE_CODE="fa"`, `LANGUAGES=[fa,en]`, `TIME_ZONE="Asia/Tehran"`,
  `USE_I18N=True`, `USE_TZ=True`, `LOCALE_PATHS`; geo-language settings:
  `GEO_LANGUAGE_ENABLED` (from `.env`), `GEO_LANGUAGE_IRAN="fa"`,
  `GEO_LANGUAGE_OTHER="en"` and `GEO_LANGUAGE_DEFAULT="fa"`.
- Static/media, security (`X_FRAME_OPTIONS`, cookies, HSTS), and auth/`LOGIN_*`.

### `dev.py`
`DEBUG=True` and template debug.

### `prod.py`
`DEBUG=False` and `CompressedManifestStaticFilesStorage` for WhiteNoise.

### `.env` variables

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | random | security key (required in production) |
| `DJANGO_DEBUG` | 0 in prod | debug mode |
| `DJANGO_ALLOWED_HOSTS` | `*` | allowed domains/IPs (comma separated); `*` for LAN/VPS without 400 |
| `DATABASE_URL` | sqlite | `sqlite:///db.sqlite3` or `postgres://…` |
| `GEO_LANGUAGE_ENABLED` | `1` in `.env.example` / `True` in code | enable/disable automatic language from IP country (`0` = off) |
| `APP_HOST` / `APP_PORT` | 0.0.0.0 / 8001 | gunicorn bind address |
| `GUNICORN_WORKERS` | 3 | worker count |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | admin / admin+123 | install only |
| `SECURE_SSL_REDIRECT` etc. | 0 | HTTPS security in production |

---

## 6) Data models (`apps/tracking/models.py`)

All models inherit `TimeStampedModel` (`created_at`, `updated_at`).

| Model | Key fields | Notes |
|---|---|---|
| `Profile` | `user` (OneToOne), `birth_date`, `height_cm`, `gender`, `location`, water/calorie goals | auto-created by a signal; `age`/`height_m` are computed |
| `WeightLog` | `weight_kg`, `measured_at` | computed `bmi` from profile height |
| `WaterLog` | `amount_ml`, `logged_at` | — |
| `Ingredient` | `name` (unique), per-100g calories/macros | food library |
| `FoodIngredient` | `food`, `ingredient`, `amount_grams` | computed `calories` |
| `FoodLog` | `meal_type`, `title`, `ingredients` (M2M via FoodIngredient), `logged_at`, `location` | computed `total_calories` |
| `ExerciseLog` | `exercise_type`, `start_time`, `end_time`, `intensity`, `location` | `duration_minutes`, `calories_burned` |
| `SleepLog` | `bedtime`, `wake_time`, `quality` (1–5) | `sleep_duration_hours` |
| `SupplementLog` | `kind`, `name`, `dosage`, `unit`, `scheduled_time`, `status`, `taken_at` | `is_taken`, `day` |
| `MealPlanFood` | `user`, `meal_type` (breakfast/lunch/dinner), `name` | favorite food per meal; unique on `(user, meal_type, name)` |
| `MealPlan` | `user`, `title`, `period_type` (weekly/monthly/seasonal/custom), `start_date`, `end_date` | computed `day_count`; index on `(user, start_date)` |
| `MealPlanEntry` | `plan`, `date`, `meal_type`, `food` (`SET_NULL`), `food_name` (snapshot) | unique on `(plan, date, meal_type)`; `display_name` uses current or snapshot name |
| `StressLog` | `level` (1–10), `note`, `logged_at` | — |

**Important rule**: computed values (age, BMI, calories, durations) are never
stored; they are `@property`. Dates are always stored as **Gregorian/UTC-aware**
and converted to Jalali only for display.

### Per-user data isolation
Every view scopes its queryset to `request.user`; accessing another user's
record returns `404` (covered by tests in `apps/tracking/tests/`). The same rule
applies to meal-plan foods, plans, detail views and deletion.

### Meal planner (service and algorithm)
The generation logic lives in `apps/tracking/meal_plan_service.py`:

- The user first saves favorite foods per meal in `MealPlanFood`; the
  `MealPlanFoodsForm` accepts one food per line, drops blank/duplicate lines within
  the same meal, limits names to 120 characters, and replaces each meal's list on
  save without touching other users.
- Period types in `MealPlanGenerateForm`: `week` (Saturday–Friday Iranian week),
  `month` (the whole Jalali month containing the reference date), `season` (the
  whole Jalali season) and `custom` (requires an end date, maximum 366 days).
  Jalali boundaries are computed with `jdatetime` and `apps.jalali_utils`; dates
  are stored as Gregorian.
- Every meal must have at least one food; otherwise `MealPlanError` is raised
  with a Persian message and no plan is created.
- Avoiding repeats across a week (21 weekly slots = 7 days × 3 meals) requires at
  least 7 distinct foods per meal and 21 distinct foods in total. With fewer foods
  or heavily overlapping meal lists the plan is still created, but the service
  returns `warnings` that the UI displays as warning messages.
- Food names are assigned to the weekly slots with bipartite matching (Kuhn's
  algorithm) so each food name appears only once per week, even across meals;
  unmatched slots fall back to the least-used option from that meal.
- Lists rotate between weeks with `_rotate` for variety, and the previous week's
  last dinner is prevented from repeating in the next week's first day (by
  swapping within the same meal of that week or using an unused food).
- Plan creation runs inside one `transaction.atomic()` and entries are saved with
  `bulk_create`. Each `MealPlanEntry` stores the food name as a `food_name`
  snapshot in addition to the FK; if the food is later deleted, `food` becomes
  `NULL` and the snapshot remains; if the food is renamed, `display_name` shows the
  new name.
- Helpers: `period_range`, `week_start`, `jalali_month_range`,
  `jalali_season_range`, `matching_is_complete`, `plan_weeks`, `weeks_display`,
  `format_date_numeric`, `format_range` and `weekday_name` (dates/weekdays follow
  the active language: Jalali with Persian digits in Persian, Gregorian in English).
- Views in `apps/tracking/meal_plan_views.py`: `MealPlanHomeView` (forms + the
  user's plan list), `MealPlanDetailView` (weekly/day table with today highlight
  and print button) and `MealPlanDeleteView` (owner only). All require login and
  return 404 for another user's records.
- Admin: `MealPlanFoodAdmin`, `MealPlanAdmin` and `MealPlanEntryAdmin` are
  registered with localized/Jalali date display.

---

## 7) URLs

| Path | Name | Purpose |
|---|---|---|
| `/` | `dashboard:home` | dashboard |
| `/data.json` | `dashboard:data` | chart JSON data |
| `/offline/` | `dashboard:offline` | offline fallback page |
| `/sw.js` | `dashboard:sw` | Service Worker at root scope |
| `/accounts/login/` | `accounts:login` | sign in |
| `/accounts/logout/` | `accounts:logout` | sign out (POST) |
| `/accounts/password-change/` | `accounts:password_change` | change password |
| `/accounts/profile/` | `accounts:profile` | edit profile |
| `/track/<domain>/` | `tracking:<domain>_list` | list entries |
| `/track/<domain>/new/` | `tracking:<domain>_create` | create |
| `/track/<domain>/<pk>/edit/` | `tracking:<domain>_update` | update |
| `/track/<domain>/<pk>/delete/` | `tracking:<domain>_delete` | delete |
| `/reports/` | `reports:index` | report index |
| `/reports/<slug>/` | `reports:report` | one report (HTML/HTMX/CSV) |
| `/track/meal-plan/` | `tracking:meal_plan` | meal-plan home: food lists, build plan, saved plans |
| `/track/meal-plan/<pk>/` | `tracking:meal_plan_detail` | meal-plan table (owner only) |
| `/track/meal-plan/<pk>/delete/` | `tracking:meal_plan_delete` | delete a meal plan (owner only) |
| `/i18n/setlang/` | `set_language` | Django language switch |
| `/admin/` | — | Django admin |

`<domain>` is one of: `weight`, `water`, `food`, `exercise`, `sleep`,
`supplements`, `stress`, `ingredients`.

---

## 8) Bilingual system (Persian / English)

### Why this architecture?
UI strings are spread across dozens of templates and Python classes. To switch
the whole interface to English without rewriting every template, the project
combines:

```
GeoLanguageMiddleware (language from IP country when no manual cookie)
        ↓
LocaleMiddleware (language from session/django_language cookie)
        ↓
LocalizationMiddleware (automatic HTML translation when language is en)
        ↓
templates + tr() in Python + |tr template filter
```

### Files in `apps/localization/`

| File | Role |
|---|---|
| `translations.py` | `EN` dictionary (Persian → English) + `translate()` and `tr()` |
| `middleware.py` | parses HTML and translates text nodes and `title`/`aria-label`/`placeholder`/`alt`. `<script>`/`<style>` are never touched. Composite patterns like `Select X to change` are supported. |
| `dates.py` | `is_english()`, `local_date()`, `local_datetime()`, `local_short_date()` — Persian: Jalali, English: Gregorian |
| `formatting.py` | `local_digits()` and `local_number()` — Persian/Latin digits |
| `context_processors.py` | `APP_LANG`, `APP_IS_ENGLISH`, `CURRENT_DATE_DISPLAY`, `CURRENT_TIME_DISPLAY` |
| `geo.py` | country header / IP lookup via binary search over offline Iranian ranges + `GeoLanguageMiddleware` |
| `data/iran_ip_ranges.txt` | offline Iranian IPv4 and IPv6 ranges (source: ipverse/country-ip-blocks, CC0-1.0) |

### How to make a new string bilingual
1. **Dynamic** string (built in views/services) → `tr("text")` in Python.
2. String in a **template** → `{{ "text"|tr }}` (after `{% load i18n_tags %}`).
3. **Static** HTML string → just add it to `EN` in `translations.py`; the
   middleware translates it automatically.
4. String inside **JavaScript** → `'{{ "text"|tr|escapejs }}'`.

> The middleware only translates text that **exactly** matches a key, so
> user data (food names, notes, etc.) is left untouched.

### Language selection in the UI
The 🌐 icon in the header opens a dropdown with "فارسی" and "English". Forms
POST to `/i18n/setlang/`; Django stores the choice in the `django_language`
session/cookie. `base.html` uses `LANGUAGE_BIDI` for `dir` and picks
`bootstrap.rtl.min.css` or `bootstrap.min.css`.

### Automatic language selection by IP country
When the user has not chosen a language manually (no valid `django_language`
cookie), `GeoLanguageMiddleware` in `apps/localization/geo.py` selects the
language:

- CDN/proxy country headers (`CF-IPCountry`, `X-Vercel-IP-Country`,
  `X-AppEngine-Country`, `X-Country-Code`, `X-Geo-Country`) take priority;
  unknown codes such as `XX` are ignored.
- Otherwise the client IP is matched against an **offline** list of Iranian IPv4
  and IPv6 ranges in `apps/localization/data/iran_ip_ranges.txt` using binary
  search over merged intervals.
- Iranian IP → Persian, non-Iranian IP → English; private/local/loopback/CGNAT
  and unknown IPs → Persian (`GEO_LANGUAGE_DEFAULT`).
- Client IP extraction supports `CF-Connecting-IP`, `X-Real-IP`, the first valid
  IP in `X-Forwarded-For`, and `REMOTE_ADDR`; `IPv4-mapped IPv6` and `IP:port`
  forms are handled too.
- A manual language choice from the 🌐 menu sets a valid `django_language` cookie,
  so it is preserved and automatic detection no longer overrides it.
- Enabled by default (`GEO_LANGUAGE_ENABLED=1` in `.env`); set
  `GEO_LANGUAGE_ENABLED=0` to disable it. No network request is made for geo
  detection.
- No new dependency is added: detection uses the standard `ipaddress` module, and
  the range list is loaded once per process and cached with `lru_cache`.

### Bilingual tests
`apps/localization/tests/test_i18n.py` verifies: complete removal of sign-up,
Jalali dates in Persian, Gregorian dates in English, dashboard translation,
switching back, Gregorian form inputs in English, the `create_admin` command, and
10 automatic-language tests (Iranian/foreign IPv4 and IPv6, private IP, country
header priority, `X-Forwarded-For`, preserving manual choice and disabling via
settings).

---

## 9) Jalali dates and live clock

### `apps/jalali_utils.py`
The single place for date conversion: `to_jalali`, `parse_jalali` (Jalali input
→ Gregorian), `jalali_date`, `jalali_datetime`, `jalali_short`,
`to_persian_digits`, `fa_weekday`. `parse_jalali` accepts Gregorian years
greater than 1600 so English forms work too.

### `apps/jalali_form_fields.py`
`JalaliDateField` / `JalaliDateTimeField` parse Jalali text input.
`JalaliDateTimeInput` is language-aware:
- Persian: Jalali placeholder + popup calendar (`data-jalali-datepicker`).
- English: `YYYY-MM-DD HH:MM` placeholder and **no** Jalali calendar.

### Date/time picker (HandyControl style)
`static/js/jalali_picker.js` builds one popup that combines a month calendar
with an analogue clock dial:
- Persian: Jalali calendar, Persian month/weekday labels and digits, week
  starts on Saturday.
- English: Gregorian calendar, English labels, week starts on Sunday.
- Month selection from the title, hour/minute selection on the clock dial or
  via numeric inputs, plus “Now”, “Clear” and “Done” actions.
- The value written to the input is exactly the format parsed by the server
  (`۱۴۰۴/۰۸/۱۹ ۱۴:۳۵` in Persian, `2026-12-10 14:35` in English).
- Styles live in `static/css/datetime-picker.css`; every colour and the font
  come from `theme.css` variables, so the widget matches light and dark mode.

### `apps/tracking/templatetags/jalali_tags.py`
Template filters:
- `|jalali` → `local_date` (Jalali/Gregorian based on language)
- `|jalali_datetime` → `local_datetime`
- `|jalali_short` → `local_short_date`
- `|fa_digits` → `local_digits`
- `|fa_weekday`
- always-Jalali versions: `|jalali_always`, `|jalali_datetime_always`,
  `|jalali_short_always`, `|fa_digits_always`

### Live clock
`static/js/clock.js` updates the clock and date every second with
`Intl.DateTimeFormat`:
- Persian: `fa-IR` + `calendar: 'persian'`
- English: `en-GB`
The initial value (without JS) comes from `context_processors.app_globals`.

---

## 10) Dashboard and health score

- `apps/dashboard/services.py`:
  - `build_summary(user)` — today's summary (water, calories, exercise, sleep,
    medication, stress).
  - `health_score(...)` — a 0–100 score weighted: water 25, sleep 25,
    exercise 20, stress 15, medication 15. Components without data are dropped
    and remaining weights are rescaled.
  - `chart_series(user)` — chart series (weight/water/sleep/exercise/stress/meals).
  - `today_meal_plan(user, day)` — today's meal summary for the dashboard card:
    the active plan (range covering today, newest if several) or, if none, the
    latest saved plan, plus today's breakfast/lunch/dinner and `has_active` /
    `has_plan` flags.
  - Labels/units use `tr()` and numbers use `local_number()`.
- `apps/dashboard/views.py`: `DashboardHomeView` (adds `meal_plan` to context),
  `ChartDataView` (`/data.json`), `OfflineView`, `service_worker`.
- `templates/dashboard/home.html`: cards + 6 Chart.js charts + a "Today's meal
  plan" card with three states: today's meals from the active plan, latest plan
  with a "No plan covers today" note when no plan is active, and an empty state
  with a "Build meal plan" button. "View plan" and "All plans" buttons link to the
  meal-plan pages. JS labels are translated with `{{ "…"|tr|escapejs }}`.
- Dashboard quick buttons (log food, log exercise, meal plan, log water) all use
  `btn-brand` for a consistent theme look.
- The delete confirmation page (`templates/tracking/object_delete.html`) uses a
  `.confirm-box` styled with theme CSS variables (`--tile-soft`, `--ink`,
  `--line`), fixing the unreadable light `bg-light` box in dark mode.

Exact score formula:

| Component | Weight | Score |
|---|---|---|
| 💧 Water | 25 | percent of daily goal (capped at 100) |
| 🌙 Sleep | 25 | 7–9 h = 100; each hour off deducts 30 points |
| 🤸 Exercise | 20 | relative to 30-minute goal (capped at 100) |
| 💠 Stress | 15 | inverted: level 1 → 100, level 10 → 0 |
| 💊 Medication | 15 | taken ÷ (taken + skipped) |

---

## 11) Reports and CSV

- `apps/reports/registry.py`: defines each report (title, columns, row builder).
  Column formats: `text`, `number`, `jalali_date`, `jalali_datetime`.
- `apps/reports/filters.py`: per-model `FilterSet` (date range, type, intensity…).
- `apps/reports/views.py`:
  - `?csv=1` → CSV with BOM for Excel; headers and values via `translate()`.
  - HTMX request → returns only the table panel (no refresh).
  - No JS → full page using GET parameters.
- Dates render via `local_date`/`local_datetime`; numbers via `local_number`.

---

## 12) Accounts and administration

### Login/logout and profile
`apps/accounts/`: `SignInView`, `SignOutView` (POST only),
`PasswordChangeScreenView`, `ProfileEditView`. **Public sign-up has been
removed**; its link/route/template/form no longer exist.

### Create an administrator
`apps/accounts/management/commands/create_admin.py`

```bash
python manage.py create_admin                 # admin / admin+123
python manage.py create_admin --reset         # reset password
python manage.py create_admin --username boss --password 'S3cret!'
```

- Idempotent: if the user exists, the password is not changed (unless `--reset`).
- Always guarantees `is_staff` and `is_superuser`.

### Admin panel
`templates/admin/base_site.html` matches the panel style to the project
font/theme, and `apps/jalali_admin.py` adds the Jalali date widget.

---

## 13) Offline and PWA

- `static/manifest.json` + `static/sw.js` (served at `/sw.js` for full scope).
- The Service Worker precaches the app shell (CSS/JS/fonts/vendors); pages are
  network-first with a cached fallback and `/offline/` for no-network mode.
- No external (CDN) URLs in templates/JS/CSS; only vendor license headers.
- Offline install: all wheels are in `wheels/`, all assets in `static/vendor/`.

### Install on a phone
Open the page in a browser → browser menu → "Add to Home screen".

---

## 14) Tests

```bash
.venv/bin/python manage.py test
```

Coverage (**215 tests** in total): model calculations, data isolation, CRUD and
food formset, meal planner (26 tests: Jalali week/month/season boundaries, no
repeated food within a week, rotation and week boundaries, shortage warnings,
snapshot after food deletion, forms, views, owner isolation and theme-safe delete
page), dashboard and score services, today's meal-plan dashboard card (active plan,
latest-plan fallback, per-user isolation), JSON, report filters/CSV/HTMX/pagination,
authentication, Jalali round-trip conversion, bilingual behavior and sign-up
removal, automatic language selection from IP, and the `create_admin` command.

Run only the bilingual tests:

```bash
.venv/bin/python manage.py test apps.localization
```

Run only the meal-plan tests:

```bash
.venv/bin/python manage.py test apps.tracking.tests.test_meal_plan
```

---

## 15) Maintenance and common changes

| I want to… | Where |
|---|---|
| change the English wording of a phrase | `apps/localization/translations.py` → `EN` |
| add a new dynamic string | `tr("…")` in Python |
| add a new template string | `{% load i18n_tags %}` then `{{ "…"|tr }}` |
| add a new tracking form/field | `apps/tracking/models.py` + `forms.py` + `views.py` + `urls.py` + template |
| add a report | `apps/reports/registry.py` (register in `REPORTS`) |
| change health-score goals/weights | `apps/dashboard/services.py` (`WEIGHT_*`) |
| change meal-plan rules | `apps/tracking/meal_plan_service.py` (`MIN_FOODS_PER_MEAL`, `MIN_UNIQUE_FOODS`, `MAX_PLAN_DAYS`, assignment algorithm) |
| update the Iranian IP range list | `apps/localization/data/iran_ip_ranges.txt` (one CIDR per line; IPv4 and IPv6) |
| disable/enable automatic language selection | `.env` → `GEO_LANGUAGE_ENABLED=0` or `1` |
| update the whole project from GitHub | `./update.sh` (backup in `backups/`, no data deleted) |
| change port/host | `.env` (`APP_PORT`, `APP_HOST`) |
| create an admin user | `python manage.py create_admin` |
| generate demo data | `python manage.py seed_demo` |

After changing models:

```bash
.venv/bin/python manage.py makemigrations
.venv/bin/python manage.py migrate
```

After changing static files in production:

```bash
./restart.sh                              # runs collectstatic automatically
# or manually:
.venv/bin/python manage.py collectstatic --noinput
```

---

## 16) Troubleshooting

| Problem | Fix |
|---|---|
| `python3-venv` missing | `sudo apt install python3-venv` |
| offline install fails | ensure `wheels/` is complete; install uses `--no-index` |
| port already in use | change `APP_PORT` in `.env` |
| `Server Error (500)` right after `./restart.sh` | an old gunicorn still holds the port; run `./stop.sh` then `./restart.sh` (now automatic) and check `ss -ltnp \| grep ':8001'` |
| service won't start | check `logs/error.log` |
| static files fail to load | `collectstatic --noinput` then `restart.sh` |
| Jalali date rejected | format `۱۴۰۴/۰۸/۱۹` or `۱۴۰۴-۰۸-۱۹`; Persian digits accepted |
| language won't change | clear the `django_language` cookie and select again |
| automatic language does not match the IP country | check `GEO_LANGUAGE_ENABLED=1`; behind a proxy/CDN send `CF-IPCountry` or `X-Forwarded-For`/`X-Real-IP` correctly; private/local IPs default to Persian |
| meal plan repeats a food | each meal needs at least 7 distinct foods and 21 distinct foods in total; read the warnings above the form |
| `update.sh` fails to fetch from GitHub | check internet access to `github.com`, then run `./update.sh` again; data and `backups/` are untouched |
| `admin` can't log in | `python manage.py create_admin --reset` |

---

## 17) Production security

- `DJANGO_DEBUG=0` and a random `DJANGO_SECRET_KEY`.
- Restrict `DJANGO_ALLOWED_HOSTS` to real domains/IPs.
- With HTTPS: `SECURE_SSL_REDIRECT=1`, `SESSION_COOKIE_SECURE=1`,
  `CSRF_COOKIE_SECURE=1`, and HSTS if appropriate.
- Before release: `.venv/bin/python manage.py check --deploy`.
- Change the default `admin+123` password immediately.

---

## 18) Recent changes (Changelog)

- **Meal planner**: added `MealPlanFood`, `MealPlan` and `MealPlanEntry` models
  (migration `tracking.0002`), `apps/tracking/meal_plan_service.py`, views/URLs/
  forms/admin/templates and tests; weekly, Jalali-monthly, seasonal and custom
  ranges with no repeated food within a week, rotation between weeks, avoiding
  repeating the previous week's last dinner on the next week's first day, and
  shortage warnings.
- **Dashboard card**: shows today's meals from the active meal plan (or the latest
  plan and an empty state) with view/build/all-plan links; dashboard quick buttons
  now consistently use `btn-brand`.
- **Dark-mode fix**: the delete confirmation box now uses `.confirm-box` and theme
  variables instead of `bg-light`.
- **Automatic language from IP**: added `GeoLanguageMiddleware`,
  `apps/localization/geo.py`, the offline list `data/iran_ip_ranges.txt`, the
  `GEO_LANGUAGE_ENABLED` setting and 10 new tests; manual 🌐 language choice is
  fully preserved and no network request is made.
- **Update script**: added `update.sh` to pull the latest code from
  `github.com/HadiJad/health-companion` with backups of `.env` and `db.sqlite3`,
  full data preservation, `git stash` for local changes, then dependency/migration/
  static updates and a service restart; added `backups/` to `.gitignore` and
  updated `install.sh` and documentation.
- **Translations/docs**: added English translation keys for meal-plan and dashboard
  strings in `translations.py` and updated Persian/English docs and README.
- **Tests**: 215 tests pass in total (previously 205).
