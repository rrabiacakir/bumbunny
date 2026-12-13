# Deployment and handover (not yet validated on a live host)

## 1. Before enabling public use

- Confirm the menu photo date, product spellings and 350 TL campaign eligibility with the owner; obtain actual product photos, dietary information and permission to publish. Set actual stock, hours, phone, WhatsApp and special-day announcement.
- Choose a real domain and Linux host with MySQL 8, persistent disk and HTTPS. Do not expose MySQL or the development server publicly. Use a dedicated database account; after schema creation restrict application permissions to needed data operations. Use distinct, strong passwords and a random secret. Keep the `.env` outside any served directories.
- Keep event collection disabled until the cafe's privacy notice, data retention/deletion policy, contact procedure and HTTPS privacy URL (`EVENT_PRIVACY_URL`) are approved. If optional staff notifications are enabled, test SMTP and avoid real personal data in the academic demonstration. A request is not a confirmed reservation.

## 2. Example Linux deployment

Install Python 3.11+, create a virtual environment, install `backend/requirements.txt`, prepare the database and initialize it as described in README. Set environment variables (example values below are placeholders, not a real domain/password):

```dotenv
PUBLIC_BASE_URL=https://your-real-domain.example
COOKIE_SECURE=true
DEMO_MODE=true
FLASK_DEBUG=false
UPLOAD_DIR=/var/lib/bumbunny/uploads
```

Create the uploads directory and assign it to the unprivileged application service account. Do not use a temporary container directory. Remove `ADMIN_PASSWORD` after initial setup. Start with one Waitress process behind a TLS reverse proxy (keeps current process-local rate limiter in one process):

```bash
cd /opt/bumbunny/backend
/path/to/venv/bin/waitress-serve --listen=127.0.0.1:5000 --call app:create_app
```

Run this command under a service supervisor such as systemd with automatic restart and working directory `/opt/bumbunny/backend`. Configure Nginx or an equivalent reverse proxy with the actual domain/TLS certificate. Example inside the HTTPS server block:

```nginx
client_max_body_size 12m;
location / {
    proxy_pass http://127.0.0.1:5000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}
```

Restrict allowed hostnames and redirect HTTP to HTTPS. Set a reverse-proxy rate limit on login/event endpoints before launch (application rate limiter currently sees the proxy address, not a trusted client IP; configure proxy-aware IP handling only with a known trusted proxy). Review TLS/security headers and monitoring. Test `/api/health`, actual login, menu edits, image upload and retention after restart. Turn `DEMO_MODE=false` only after acceptance; verify canonical URLs, Open Graph image and `/sitemap.xml`. The JSON-LD address is currently static in `frontend/index.html`; update it if the address changes. Search ranking is not guaranteed.

## 3. Backup and restore

`ops/backup.sh` writes compressed MySQL and upload backups plus checksums; requires MySQL 8 client, gzip, tar and sha256sum. Keep credentials in a private `chmod 600` MySQL client config, e.g. `[client]` followed by `host`, `user`, `password`. Use a dedicated backup account with appropriate privileges. Example invocation (replace paths):

```bash
MYSQL_BACKUP_CNF=/etc/bumbunny/backup.cnf DB_NAME=bumbunny \
UPLOAD_DIR=/var/lib/bumbunny/uploads BACKUP_DIR=/srv/private-backups/bumbunny \
/opt/bumbunny/ops/backup.sh
```

Schedule nightly using your server scheduler, monitor failures, use encryption and off-site copies, set retention in line with privacy policy. For consistency between database and uploads, prevent admin writes/upload/deletion during backup or take coordinated snapshots. Run restore drills on a separate database/empty upload directory, never overwrite the live data blindly. Check `sha256sum -c SHA256SUMS`, restore SQL via `gzip -dc database.sql.gz | mysql --defaults-extra-file=/path/to/restore.cnf restore_database`, and restore uploads with `tar -xzf uploads.tar.gz -C /path/to/empty-restore-uploads`. Store a protected separate copy of runtime configuration and secret recovery procedure. The backup script was syntax-checked, not executed against MySQL.

## 4. Launch gates

- Actual MySQL integration tests, phone/browser visual tests, complete owner workflow and verified QR scan against HTTPS domain.
- Test unauthorized/STAFF/OWNER access, CSRF header checks, login rate limiting, token invalidation, upload validation, bulk price conflict and rollback, backup restoration. Password reset is an operator-assisted process via `manage.py create-admin` (same username/role), not an email-reset system. Logout clears cookie but does not centrally revoke stolen tokens until expiry/password change; address with revocable sessions if needed. Process-local rate limiter and cache require review before multiple workers. Do not claim a security audit has been performed.
- For updates, preserve the database and uploads; never reseed a live menu. Test migrations on a copy. Use an explicit support owner and update schedule.

## Site branding
OWNER users can upload or reset home image, organization image and header logo under İşletme Ayarları. Existing settings receive defaults for missing image slots; no schema migration or reseeding is needed. Uploads share the configured persistent UPLOAD_DIR. Verify the Railway volume before uploading and test replacement, reset, access control and persistence on a staging copy. The Open Graph images use the committed default photos. Complete and approve the privacy notice and processing arrangements before collecting real event requests.

## Owner-managed site copy
The OWNER-only Site Metinleri tab edits public copy, navigation labels, selected placeholders and page SEO metadata. Changes are stored as a sparse site_copy map in existing site_settings JSON; old settings remain compatible and no schema migration/reseed is required. Each field has a length limit and reset-to-default option. HTML is escaped server-side and dynamic copy is inserted as text, not HTML. Legal notices and safety/validation messages are not editable here. Verify saves, resets, authorization and updated public metadata in staging before enabling on the live site.
