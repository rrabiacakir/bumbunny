# Review and repair report

## Root-cause candidates

All public pages use root-relative CSS, JS, images and API URLs. Flask provides the routes, not a standalone HTML file. Opening a file directly or serving the wrong directory can lose assets and dynamic content. The exact white-screen cause on the user's PC is not proven; check browser URL, console, Network and backend terminal. The original home contains static HTML, so a completely empty page is not established by source inspection alone.

## Applied fixes

- Added a separate dependency-free, read-only public preview server and Windows launcher. It uses the original seed data and is clearly labelled. No admin or event submission in preview.
- Fixed layout risks: missing gallery tile dimensions, badges overlapping photo-less product cards, horizontal category overflow, excessive nested section padding, mobile hero sizing.
- Added visible error feedback for failed gallery/campaign API calls, timeout and invalid JSON handling, stale data notice; fixed menu error-state behavior and category refresh.
- Corrected map query spelling and removed unconfirmed opening hours; kept original address and brand design.
- Rejected non-finite prices, non-object JSON payloads, invalid category cycles and null category order on updates. Password validation preserves exact characters and enforces bcrypt byte limit. Login/logout require the application request header.
- Removed known/empty JWT secret defaults; require a user-generated secret. Local Flask binds to loopback. Health endpoint checks database. Added gitignore for secrets, logs and uploads.
- Removed misleading email-delivered confirmations. Full-stack demo is labelled by default; sample data must be replaced before production.

## Comparison with the presentation

Slides 2–6: four public sections and management features are in the source. Menu has seven specified categories, gallery, map and Instagram. The code has endpoints for CRUD, images, availability and auth, but their actual persistence and authorization were not verified in this environment. Product seed includes no product images. Confirmed hours and genuine menu content remain missing. Slides 7–8: original HTML/CSS/JS, Python and MySQL stack and colour palette retained. Slides 11–15: gallery upload, price updates, campaign/event and audit code exist; the actual API/database behavior needs full integration tests. Visitor fallback uses last good in-process data if available rather than the slide's static fallback; an initial DB failure returns 503. The update endpoint returns 200, unlike the slide's 201 update response. No presentation was changed.

## Verification and limitations

- Python syntax compiled; all seven frontend JavaScript files passed Node syntax checking.
- Preview server was started and tested via HTTP (see `tests/test_preview.py`).
- Flask, PyMySQL and MySQL are not installed in this environment; dependency installation was attempted and failed. No actual MySQL CRUD, auth, email, or production security verification was performed.
- Chromium navigation to local file and localhost was blocked by the environment; screenshots and visual/interactive browser checks could not be obtained. CSS changes are source-reviewed, not visually validated. Test on Windows with browser developer tools and mobile viewport before submission.
- Existing caching, JWT session revocation, production deployment, email reliability, data privacy and real business content require further work. This archive must not be treated as ready for public production.
