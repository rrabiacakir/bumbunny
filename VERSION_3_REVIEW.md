# V3 review

- Public header and footer no longer link to staff login. Direct `/admin/login` remains protected by the existing authentication mechanism. Existing admin page button opens public site in a separate tab.
- Dedicated public `/organizasyon` page, linked from home, gallery, navigation and footer. Guest account not required. Form contains contact name, purpose, date/time in Istanbul, party size, phone, email and optional note. Server validates required fields; no automatic booking or customer email.
- New `purpose` database field, additive migration in `manage.py init-db`. Legacy records remain readable with a fallback label. Existing requests, account records and prices are not reset by migration.
- Admin event cards, contact links, status filters and manual status transitions. Only authenticated admin can read or change requests. Optional generic live staff email; no SMTP-less personal-data log.
- Local preview shows disabled form and does not accept data. Full local demo requires owner enablement and fake data only. Live event collection requires owner enablement, HTTPS base URL, secure-cookie setting and HTTPS privacy URL. This does not replace legal/operational review.
- Corrected V2 public-page canonical URL variable shadowing.
- Kept original Flask/MySQL stack, menu seed (92 items / eight categories / 350 TL campaign) and other V2 functions. No customer registration, online payments, automatic capacity scheduling or additional services.
- Windows setup helper generates a random secret without saving an administrator password. New database suggested for fresh demo. No credentials shipped.

## Verified in execution environment

Python compile checks; all JavaScript syntax checks; four Python unit test groups (including collection policy); four opening-hours assertions; eight HTTP preview tests (including organization form fields, no public admin link and read-only behavior). ZIP integrity checked.

## Not verified in execution environment

Flask/PyMySQL installation failed (no package available in this environment); no MySQL server available. Actual login, MySQL migration, event insert/list/status update, Windows batch script execution, SMTP and browser/mobile interaction require local acceptance testing. See `KURULUM_TR.md` for exact steps. Do not represent this package as production-ready or claim the actual integration has passed.
