# Version 2 change log and test limits

## Data

92 products in eight categories transcribed manually from the supplied photo (21 hot coffee, 19 iced coffee, 13 desserts, 7 summer drinks, 9 frozen, 4 milkshake, 6 tea, 13 soft drinks). Campaign: coffee + dessert 350 TL. No eligible product list provided, so no list is asserted; admin can select it later. No fictitious sizes, tags, ingredient claims, dessert descriptions or product pictures added. Default availability is true (the photo does not tell us live stock). No item is marked fresh daily until confirmed. Some menu spellings were normalized for Turkish characters and common coffee names; confirm unusual names such as Ice Deady Eye, Cedric, and Egzotik İsveç Pasta with the owner. All previous demo prices were removed from seed/preview, not from any existing MySQL installation.

## Implemented

- Sticky category/filter controls, accent-tolerant search, compact drinks layout, availability and verified-tag filters; no labels applied to unverified products. Turkish-first public menu, homepage and navigation. Real dessert photos can be uploaded from the existing panel.
- Settings persistence with owner-only write, validated URL and phone, weekly schedules including overnight hours, announcement, maps directions, contact actions only when set, event enable switch default off. Hours reflect normal weekly schedule, not a live presence sensor or holiday exceptions.
- Admin summary, guarded availability switch, owner-only bulk price preview and atomic apply with stale-price conflict detection, high-resolution PNG QR download for configured HTTPS origin. Existing product/gallery/campaign/event admin preserved.
- Bounded image upload (12 MB request and 25 MP source), format verification and WebP conversion, password-change token invalidation, extra cache-control, explicit public-origin SEO URLs, deployment and backup guide.

## Checks performed in this environment

- Python compileall and Node syntax checks for frontend JavaScript passed.
- 7 local preview HTTP test methods passed; data, selected prices, campaign, settings, read-only and source isolation verified. 3 Python logic test methods passed (seed, settings validation, decimal pricing), 4 JavaScript opening-hour assertions passed.
- Chromium navigation failed with ERR_BLOCKED_BY_ADMINISTRATOR. No rendered-screen, interactive UI or real-device verification claimed. Flask, PyMySQL and bcrypt unavailable in this runtime; no actual MySQL admin, transaction, QR endpoint, upload, SMTP or live deployment tested. The backup shell script has not been run against a database.

## Deferred

Full language switching/admin translation, actual product photos and ingredients, drag/drop product ordering (category sort order already exists), real reservation workflow, reviews/Instagram feed, analytics, special-date hours, managed object storage and automated host provisioning. Production security requires further review (session revocation, shared rate limiting, privacy, proxy configuration and restore test). See DEPLOYMENT.md.
