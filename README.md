# Bum Bunny Coffee — website

HTML/CSS/JavaScript frontend, Flask REST API, MySQL database. Version 3: a cafe-oriented academic prototype with production preparation, not a production-certified service.

For the current Turkish step-by-step guide (including the new organization form, direct admin entry and safe V2 migration), see `KURULUM_TR.md`.

## 1. Local frontend preview (no database or packages)

Extract the ZIP. On Windows, double-click `START_PREVIEW.bat`, or open PowerShell in the project root (the folder containing `preview.py`):

```powershell
py -3 preview.py
```

Open http://127.0.0.1:8000 in the browser. Leave the terminal open; Ctrl+C stops the server. If `py` is not available, use `python preview.py` (Python 3.10+). Do not open HTML files directly, or start Live Server at the ZIP/project root: the app expects `/css`, `/js`, `/img`, `/menu`, and `/api` at the server root.

The preview serves the actual public frontend with menu data transcribed from the supplied printed price list in `backend/seed_data.py` (92 products, eight categories). It is read-only, binds only to localhost, cannot log in, cannot change data, and does not collect event information. It is not a substitute for testing Flask/MySQL. External Google fonts and the map require Internet access; the map link is available separately.

## 2. Full academic demo (Flask + MySQL)

Install Python 3.10+ and MySQL 8, start the MySQL service. Run the following SQL as a database administrator in MySQL Workbench (replace the example password with your own):

```sql
CREATE DATABASE IF NOT EXISTS bumbunny CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'bumbunny'@'localhost' IDENTIFIED BY 'REPLACE_WITH_YOUR_OWN_PASSWORD';
GRANT ALL PRIVILEGES ON bumbunny.* TO 'bumbunny'@'localhost';
```

From the project root in PowerShell:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
notepad .env
```

In `.env`, set `DB_PASSWORD` to your MySQL password, `SECRET_KEY` to the generated random value, and `ADMIN_PASSWORD` to a unique password (10+ characters, maximum 72 UTF-8 bytes). Keep `COOKIE_SECURE=false` for HTTP localhost only and `DEMO_MODE=true`. Save the file. Then:

```powershell
.\.venv\Scripts\python.exe manage.py setup
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 for the public site and http://127.0.0.1:5000/admin for the administrator. Use the `.env` username and password. Do not share `.env` or real credentials. After first setup, remove `ADMIN_PASSWORD` from `.env`; do not run setup repeatedly, as the admin command can reset passwords. For subsequent launches, run only `app.py`. `/api/health` checks actual database connectivity. If it fails, check the MySQL service and credentials. Never run `seed --force` or `init-db --drop` against a real café database.

## 3. Academic acceptance tests (full server)

- Open all four public pages, test phone layout, filter/search and gallery.
- Attempt admin API writes while logged out: 401. Log in with the wrong password: 401. Valid admin login succeeds.
- Add a category/product, edit price and availability, refresh the public menu and verify changes, then restart server and confirm persistence.
- Reject negative/NaN prices, missing product names, invalid image types; verify 422 rather than 500.
- Upload a genuine dessert image, confirm that it is displayed publicly, delete test product and verify persistence.
- If testing events, use fictitious contact data only. V3 stores requests in the admin panel and does not send automatic customer email. Optional live staff email contains no customer details. Without SMTP, notifications are skipped.

## 4. Before real café use

Confirm all names, prices, allergen/dietary claims, images, hours, campaign details, and permissions with the owner. Prices are transcribed from the provided photo, but confirm that the list remains current, campaign eligibility, spellings, ingredients and stock before disabling DEMO_MODE. Do not publish the local preview. Set up HTTPS, unique owner account and secrets, backups for MySQL and uploads, persistent storage, privacy controls for the event form, reliable email delivery if enabled, and real-device testing. Review JWT revocation, shared rate limiting, cache freshness and security tests. Serve Flask via a production WSGI server behind HTTPS (`COOKIE_SECURE=true`) rather than the development server. Public pages are now Turkish-first, with some legacy English messages; the complete bilingual version and full admin translation are deferred.

See `REVIEW.md` for changes and verified limitations.

## Version 2: upgrading an existing installation

Stop the previous preview process (Ctrl+C), extract this ZIP into a new directory, and run the new preview. If port 8000 is still occupied, set `$env:PREVIEW_PORT=8001` in PowerShell, run `py -3 preview.py`, and open http://127.0.0.1:8001.

**Existing MySQL installations do not automatically replace the old prices.** For the safest demo, create a NEW database (e.g. `bumbunny_v2`) and grant the database user access to it, set `DB_NAME=bumbunny_v2`, then run setup. `manage.py init-db` alone adds the settings table to an existing database without resetting menu data. Only for an explicitly disposable demo database, after a backup, `manage.py seed --force` replaces existing categories, products, tags, gallery and campaigns. Never run this destructive option on a live database. Password changes require signing in again; old JWTs are rejected after upgrading.

Owner settings: `/admin` → İşletme Ayarları. Enter phone and WhatsApp in international format, use `HH:MM-HH:MM` for each day, `closed` for closed, blank for unknown. Leave live events disabled until privacy/processing and a manual contact procedure are ready. SMTP is optional. QR download requires `PUBLIC_BASE_URL=https://your-real-domain` in `.env`. The QR never points to a localhost address.

Bulk prices: Products → Toplu fiyat → choose category and percentage → preview every old/new price → confirm. Changes apply transactionally; if prices changed since preview, preview again. Campaign price is independent of bulk product prices.

## Automated checks

From the root: `python -m unittest discover -s tests -p test_logic.py -v`, `node tests/test_hours.js` (if Node installed). With preview running: `python -m unittest discover -s tests -p test_preview.py -v`. For deployment and backup, see `DEPLOYMENT.md`; for remaining risks see `VERSION_2_REVIEW.md`.
