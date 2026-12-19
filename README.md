# Health Companion 🫀 — health-companion

A comprehensive **fully offline**, **bilingual (Persian/English)** personal health
tracker. Log daily weight, water, food, exercise, sleep, medication/supplements and
stress — plus a smart meal planner, **biorhythm and comparison with another person**,
a chart dashboard, a daily **health score**, and filterable reports with CSV export.

> **Full documentation**: [English](docs/en.md) · [Persian](docs/fa.md)

---

## Features

- **True bilingual UI**: Persian (RTL, Jalali calendar) and English (LTR, Gregorian
  calendar) with a 🌐 language menu that switches the whole interface, numbers and
  dates.
- **Automatic language selection from IP country**: Iranian IP → Persian,
  non-Iranian IP → English; fully offline (no CDN and a bundled local list of
  Iranian IP ranges) while preserving the user's manual 🌐 choice. Can be disabled
  with `GEO_LANGUAGE_ENABLED=0`.
- **Date/time picker** with a month calendar and an analogue clock dial
  (HandyControl style), matching light/dark themes and using Persian digits in
  Persian mode.
- **Live clock and date** in the header of every page.
- **No public sign-up** — accounts are created only by an administrator.
- **Seven tracking domains** + a food library + meal formset.
- **Smart meal planner**: save favorite foods per breakfast/lunch/dinner and build
  weekly, Jalali-monthly, seasonal or custom-range plans; no repeated dish within a
  week, variety rotation between weeks, and warnings when there are not enough
  foods (at least 7 foods per meal and 21 unique foods overall). The dashboard's
  "Today's meal plan" card shows today's meals.
- **Advanced biorhythm**: a standalone `/biorhythm/` page with full analysis of
  primary cycles (physical 23, emotional 28, intellectual 33 days) and secondary
  cycles (spiritual 53, awareness 48, aesthetic 43, intuitive 38 days), the average
  of the three primary cycles, range min/max and critical days; an interactive
  chart with per-cycle on/off toggles, a default range of one month back through
  one month ahead (with 2–3-month future views), print/PDF export, and comparison
  with another person (saved birth date and name, overlay chart, difference bars
  and similarity/alignment/opposite-phase analysis). Fully offline with no CDN.
- **Dashboard** with 6 Chart.js charts + a biorhythm chart card (three primary
  cycles, with the legend contained inside the chart card and standard spacing
  before the charts below), a 0–100 health-score ring, and a "Today's meal plan"
  card. The "Medication & supplements today" card shows today's counts only;
  logging medication is available from the dashboard quick action.
- **Unified UI/UX**: all page buttons use the same borderless emoji-plus-label
  action style as the dashboard quick actions, including quick actions for
  **log water / log food / log exercise / log medication / meal plan** and
  **all plans**. The top main menu is **sticky** while scrolling anywhere in the
  app, and a **floating ↑/↓ control** moves to the top or bottom of the page with
  one click (hidden on short pages and in print). Delete actions stay visually
  distinct in the theme's danger colour.
- **Reports** with HTMX filtering (no page refresh), pagination, and Excel-friendly
  CSV export.
- **Offline PWA**: installable on phone/desktop and opens without a network.
- **Offline installation**: all packages are in `wheels/` and all assets are in
  `static/vendor/`.

---

## Quick Start (Offline)

Requirements: Python 3.11+ and the `venv` module (on Debian/Ubuntu:
`python3-venv`).

```bash
bash install.sh
```

`install.sh` installs everything, creates the administrator account, and starts
the service automatically. Then open:

- Local: <http://127.0.0.1:8001/>
- LAN: `http://<LAN-IP>:8001/`
- VPS: `http://<SERVER-PUBLIC-IP>:8001/`

The installer prints the local/LAN/VPS URLs, the bind address, the port, and the
administrator credentials.

- Default administrator: **`admin`** — password: **`admin+123`**
  (change it after the first login).
- To install without starting the service: `bash install.sh --no-start`, then
  `./start.sh` later.
- Run/stop: `./start.sh` · `./stop.sh` · `./restart.sh`
- **Update from GitHub**: `./update.sh` — pulls the latest code from
  `github.com/HadiJad/health-companion`, updates dependencies/migrations/static
  files, and restarts the service; **no data is deleted** (`.env`, `db.sqlite3`,
  `media/`, `logs/`, `run/` and `.venv/` are preserved, and `.env`/`db.sqlite3`
  are backed up under `backups/` before updating).
- `stop.sh`/`restart.sh` stop any old or orphaned gunicorn instance still holding
  the port (preventing `Server Error (500)` after renaming/moving the project).
  `start.sh` verifies the HTTP response and fails loudly instead of printing a
  false `[ok]`.
- Port/host/database configuration: `.env`
- Logs: `logs/` — PID: `run/gunicorn.pid`

### Accessing via the server address (LAN / VPS)

The project listens on `0.0.0.0:8001` so it is reachable via the server/LAN IP.
`install.sh`, `start.sh`, `restart.sh`, and `update.sh` automatically normalize a
loopback `APP_HOST` (`127.0.0.1`, `localhost`, `::1`) in `.env` to `0.0.0.0` so
older `.env` files cannot limit access to `127.0.0.1` only. `install.sh` and
`deployment/install_systemd.sh` also try to allow the app port in the local
firewall (`ufw`/`firewalld`) when possible.

If the server address still does not open from another device, allow the port in
the firewall (and in your VPS security group / port forwarding):

```bash
sudo ufw allow 8001/tcp                              # Ubuntu/Debian with ufw
# or:
sudo firewall-cmd --permanent --add-port=8001/tcp && sudo firewall-cmd --reload
```

`DJANGO_ALLOWED_HOSTS=*` is the default and prevents `Bad Request (400)` from a
LAN/VPS IP. For tighter security, replace `*` in `.env` with an explicit list of
domains/IPs (the server's own local IPs are added automatically), then run
`./restart.sh`.

Customize the administrator account during installation:

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD='admin+123' bash install.sh
```

---

## Updating from GitHub (Without Losing Data)

Whenever a new version is published in `HadiJad/health-companion`, just run:

```bash
./update.sh
```

The script automatically:

1. Normalizes `APP_HOST` (if loopback) to `0.0.0.0`, stops the service, and backs
   up `.env` and `db.sqlite3` into `backups/update-YYYYMMDD-HHMMSS/`.
2. Fetches the latest code of the `main` branch from
   `https://github.com/HadiJad/health-companion.git` (no `git clean`; ignored data
   files remain untouched).
3. Updates Python dependencies from `wheels/` (offline), runs `migrate`,
   `collectstatic`, and `check`, then restarts the service (or uses systemd when
   the service is managed by systemd).

Your data — `.env`, `db.sqlite3`, `media/`, `logs/`, `run/`, and `.venv/` — is
never deleted or overwritten. Local source changes are saved to `git stash` and
restored when possible. Options: `--no-restart`, `--branch NAME`, `--repo URL`,
and `--help`. (Only fetching from GitHub needs internet; running the app itself
stays offline.)

---

## Development Setup (Optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --no-index --find-links=wheels -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo          # 30 days of demo data for demo/demo1234
python manage.py runserver
```

---

## Common Commands

| Command | What it does |
|---|---|
| `bash install.sh` | Full offline installation, creates `admin`, and starts the service |
| `bash install.sh --no-start` | Install without starting the service (run `./start.sh` later) |
| `./start.sh` / `./stop.sh` / `./restart.sh` | Manage the gunicorn service (`restart.sh` also re-collects static files) |
| `./update.sh` | Full project update from GitHub without deleting data, then restart |
| `./update.sh --no-restart` | Update code/migrations/static files without restarting the service |
| `bash uninstall.sh` | Completely remove the project (with confirmation) |
| `bash uninstall.sh --keep-data` | Back up database/media/`.env`, then remove everything |
| `bash uninstall.sh --yes` | Complete removal without confirmation |
| `python manage.py create_admin` | Create/ensure the administrator account |
| `python manage.py create_admin --reset` | Reset the administrator password |
| `python manage.py seed_demo` | Generate demo data (`--fresh` to rebuild) |
| `python manage.py test` | Run the full test suite (see the latest test output) |
| `python manage.py test apps.tracking.tests.test_meal_plan` | Run meal-plan tests |
| `python manage.py test apps.biorhythm` | Run biorhythm, comparison, and integration tests |
| `python manage.py test apps.localization` | Run bilingual and automatic-language tests |
| `python manage.py check --deploy` | Security checks before production deployment |

---

## Tech Stack

Python 3.11+ · Django 5.2 LTS · SQLite (development) / PostgreSQL (production via
`DATABASE_URL`) · django-filter · django-environ · jdatetime · WhiteNoise ·
Bootstrap 5 (RTL + LTR) · Chart.js · HTMX — all frontend dependencies are **local**.

---

## Meal Planner and Automatic Language Selection

- **Meal planner** from the "🍽️ Meal plan" menu or `/track/meal-plan/`:
  1) Save favorite foods for each meal (one food per line);
  2) Choose the plan type (weekly, Jalali-monthly, seasonal, or custom range) and
     a reference date;
  3) View the plan table, print it, or delete it. Plans are isolated per user and
     each user only sees their own plans.
- **Automatic language**: if the `django_language` cookie is absent, an Iranian IP
  gets Persian and a non-Iranian IP gets English. The `CF-IPCountry` header (and
  similar headers) takes priority; otherwise the offline list
  `apps/localization/data/iran_ip_ranges.txt` is used. Private/local IPs stay
  Persian. To disable, set `GEO_LANGUAGE_ENABLED=0` in `.env`. See the full
  documentation for details.

---

## Biorhythm, Comparison, and Print/PDF

- **Open the page** from the "🌀 Biorhythm" menu, the dashboard biorhythm chart
  card, or `/biorhythm/`. Calculations use the logged-in user's
  `Profile.birth_date`; if no birth date is saved, the page shows guidance to add
  it in the profile.
- **Cycles**: primary — physical (23 days), emotional (28 days), intellectual
  (33 days); secondary — spiritual (53), awareness (48), aesthetic (43),
  intuitive (38); plus the "average" cycle of the three primary cycles. Each cycle
  includes its value, direction, status, advice, range min/max, and critical days.
- **Range and display**: default is 30 days past through 30 days ahead; use
  `?future=60` or `?future=90` for 2–3-month future views and `?cycle=...` to pick
  the comparison chart cycle. Toggle each cycle in the chart with checkboxes and
  the "All / Primary only / Physical only" preset buttons; the choice is kept in
  browser `localStorage`. All biorhythm controls (print, PDF, edit birth date, and
  presets) use the unified borderless action-button style.
- **Comparison with another person**: an optional name and the other person's birth
  date (Jalali in Persian, Gregorian in English) are saved per user in the
  `BiorhythmComparison` model and persist across logout/login. The comparison chart
  shows two lines (you/other) with difference bars (`you − other`) and analysis for
  similarity, alignment, largest difference, and opposite phase. Future birth
  dates are rejected, and each user's data is only shown to or deleted by that
  user.
- **Print/PDF and dashboard**: "Print" and "Export PDF" use local `window.print()`
  and `@media print` rules (no external libraries). The dashboard biorhythm chart
  card uses `/data.json` (the `biorhythm` key) and local
  `static/js/biorhythm.js`, and shows guidance for users without a birth date.
  Migration `biorhythm.0001_initial` is applied by `install.sh`/`update.sh`.

---

## UI Controls

- **Sticky navigation**: the main top menu stays accessible while scrolling any
  page in the project.
- **Floating top/bottom control**: a compact ↑/↓ widget at the bottom corner
  scrolls to the top or bottom of the page with one click; it appears only on
  scrollable pages, disables the button that cannot move further, and is hidden
  in print. It is implemented locally in `static/js/app.js` and `static/css/app.css`
  with no CDN.
- **Unified action buttons**: page actions and the dashboard quick actions
  (💧 Log water, 🍲 Log food, 🏃 Log exercise, 💊 Log medication, 🍽️ Meal plan,
  🗂️ All plans) share the borderless `.btn-brand` style in light and dark themes.
  Destructive delete buttons remain visually distinct (borderless danger color).

---

## Project Structure

```
config/        settings and URLs
apps/
  accounts/    login/logout, profile, create_admin
  tracking/    13 models + CRUD + forms + meal planner + seed_demo
  dashboard/   stats, health score, today's meal-plan card, JSON (incl. biorhythm), sw.js
  biorhythm/   comparison model, form, calculation/analysis service, views and tests
  reports/     filters, columns, CSV/HTML/HTMX
  localization/ bilingual layer (translations, dates, digits, middleware, geo.py + Iran IP data)
templates/     templates (including biorhythm/home.html)
static/        CSS/JS/fonts/vendors (including js/biorhythm.js) + PWA
docs/          English and Persian documentation
deployment/    shared service/access helpers and systemd installer
install.sh · start.sh · stop.sh · restart.sh · update.sh · uninstall.sh
wheels/        offline pip packages
```

---

## Complete Uninstall

```bash
bash uninstall.sh              # asks for confirmation
bash uninstall.sh --keep-data  # back up db.sqlite3, media/ and .env in your home folder, then remove
bash uninstall.sh --yes        # no confirmation
```

The script stops gunicorn and removes the systemd service (if present), then
deletes the whole project directory — including `.venv`, database, media, logs,
static files, and source code. Without `--keep-data`, all data is permanently
deleted.

---

## Production Deployment

```bash
bash install.sh          # uses DJANGO_SETTINGS_MODULE=config.settings.prod and starts the service
```

Or as a systemd service:

```bash
sudo bash deployment/install_systemd.sh
```

See [docs/en.md](docs/en.md) (and [docs/fa.md](docs/fa.md)) for security details,
environment variables, and maintenance.
