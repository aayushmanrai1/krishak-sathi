# Krishak Sathi: how it fits together (23 Nov 2026, updated 2 Dec 2026)

This page describes the code as it is now. For what is approved and what is tested, see `SUPERVISOR_APPROVAL_LIST.md` and `STATUS_AND_TEST_CHECKLIST.md`.

## The parts

```
                      Farmer / buyer / admin
                                  |  phone app (Android / iOS) or a browser
                                  v
                      +-----------------------+
                      | Flutter app           |
                      | 2_mobile_app_flutter/ |
                      | (only app, 2 Dec 2026)|
                      +-----------+-----------+
                                  |  HTTP + JSON, login token (JWT)
                                  v
                      +-----------------------+
                      | FastAPI backend       |
                      | 1_backend_server/ 8000|----> OSRM (road distance)
                      +-----------+-----------+----> Gmail SMTP (one-time codes)
                                  |           +----> ONNX leaf-scan model (1_backend_server/models/)
                                  v
                      +-----------------------+
                      | MongoDB Atlas         |
                      | database krishak_sathi|
                      +-----------------------+
                                  ^
                                  | saves daily prices
                      +-----------------------+
                      | Kalimati collector    |<---- kalimatimarket.gov.np (public page)
                      | app/kalimati/         |
                      +-----------------------+
```

- **The app only talks to the backend.** It never touches the database directly. It finds the backend through `--dart-define=KRISHAK_API=...`, or, in a browser, at the address that served the page (`lib/config.dart`). On a Mac, `start_krishak.sh` builds the web version and the backend serves it (`SERVE_WEB_DIR`), so the app and the API share http://localhost:8000.
- **One app since 2 Dec 2026.** The first app was written in Streamlit (Python). The Flutter app got every screen on 24 Nov 2026; the supervisor approved Flutter on 2 Dec 2026 and the Streamlit app was removed. Its screen text moved to `2_mobile_app_flutter/tool/texts/i18n*.py`.
- **The backend** is one FastAPI app (`1_backend_server/app/main.py`) with one router file per area in `1_backend_server/app/routers/`. It creates its database indexes on start-up. If the database cannot be reached it still starts, and `/health/db` reports the problem.
- **The collector** (`python -m app.kalimati.collector`) reads today's public list. Since 25 Nov 2026 the backend also runs it by itself every 6 hours when started with `PRICE_COLLECT_EVERY_HOURS=6` (the start scripts do this). If the page cannot be read it saves nothing and the old prices stay.
- **The history reader** (`python -m app.kalimati.backfill --days 365`, 25 Nov 2026) reads one past day per request, at least 20 seconds apart, and keeps a copy in `5_data_and_sources/kalimati/`.
- **The leaf-scan model** is trained separately in Google Colab (`4_leaf_scan_model/`, MobileNetV3-small) and exported as `crop_scan.onnx` + `crop_scan_labels.json`. The backend checks the model file against the SHA-256 in the labels file before using it. Without the files the scan endpoint answers 503 and the app says "not ready". A second, tomato-only model (`tomato_scan.onnx`, EfficientNet-B0, trained on this Mac with lab and field photos, 2–3 Dec 2026, `4_leaf_scan_model/train_tomato_scan.py`) answers scans where the farmer picked Tomato; if its files are missing or changed, the all-crops model answers instead.

## Backend layout

```
1_backend_server/app/
  main.py               creates the app, CORS, safe headers, health checks
  config.py             settings from 1_backend_server/.env
  database.py           MongoDB connection, core indexes
  order_indexes.py      indexes for orders, payments, ratings, shops
  extras_indexes.py     indexes for crop reports, guides, input shops, input requests
  deps.py               "who is calling" and role checks
  security.py           password hashing, login tokens, login-attempt limit
  otp.py, notify.py     one-time codes and how they are delivered
  routers/              one file per area (see 6_documents/API.md)
  *_schemas.py          request and answer shapes, with validation
  *_rules.py            business rules, plain Python, unit-tested
  money.py              exact money and quantity arithmetic
  geo.py, routing.py    straight-line distance, OSRM road distance
  feed.py               builds the Updates list
  zone_rules.py         zones, Nepali months ("फागुन-चैत" -> months)
  practice_rules.py     crop-practice CSV reading, land units, amounts for an area
  elevation.py          height of a farm from its location (Open-Meteo)
  audit.py              admin activity log
  scan_engine.py        loads and runs the ONNX model
  kalimati/             Kalimati page reader, daily collector, history reader (backfill.py)
  scripts/              create_admin, check_db, smoke_test, seed_demo_prices, set_email
```

Rules that matter (`*_rules.py`, `money.py`, `geo.py`) import no FastAPI, so they can be tested without a server. The tests in `1_backend_server/tests/` use a fake MongoDB (`tests/fake_mongo.py`), so they need no database.

## App layout (Flutter)

```
2_mobile_app_flutter/
  lib/main.dart          starts the app
  lib/router.dart        screens and the bottom menu (side menu on a wide screen)
  lib/navigation/        the tabs of each role (4 or 5), which screen belongs to which tab
  lib/api/api_client.dart every call to the backend
  lib/state/app_state.dart who is logged in, language, "keep me logged in"
  lib/features/          the screens, one folder per area (guide, orders, listings, admin, ...)
  lib/widgets/           shared look: cards, chips, notes, layout
  lib/i18n/              screen text (texts.g.dart is made from tool/texts/i18n*.py)
  tool/texts/            all screen text, English and Nepali (plain Python files)
  tool/export_strings.py checks both languages and writes lib/i18n/texts.g.dart
  test/                  screen tests with a pretend backend, logic tests
```

Bottom menu tabs:

| Role | Tabs |
|---|---|
| Farmer | Home, Sell, Orders, Guide, Profile |
| Buyer (shop owner) | Home, Buy, Orders, Profile (since 4 Dec 2026; before: Home, Browse, Orders, Pay, Profile) |
| Admin | Home, To do, Users, Prices, More (since 4 Dec 2026; before: Home, Users, Prices, Reports, More) |

Simpler navigation (4 Dec 2026, the student found some screens hard to reach): the shop owner's Payment history opens
from Orders, "My shops" is its own page (Home card, Profile, Near me, map), and Home has "Near my shop". The admin's
"To do" tab holds four lists in one page with tabs at the top (`lib/features/admin/todo_screen.dart`, using
`KsTabbedScreen` in `lib/widgets/common.dart`): orders needing attention, complaints, crop reports, input requests.
Home tiles and notes open the right list (`/todo/todo?show=unpaid` and so on). More is grouped into three sections.

Each tab opens more screens inside it with a Back arrow (`lib/navigation/screens.dart`).

## Database collections

Database name: `krishak_sathi` (setting `MONGODB_DB`).

| Collection | Holds | Notes |
|---|---|---|
| `users` | accounts: name, phone, email, role, status, password hash | phone is unique; role is `farmer`, `buyer` or `admin` |
| `listings` | harvest listings | status `draft`, `active`, `paused`, `closed`; `remaining_c` is stock left in hundredths of a unit |
| `listing_photos` | up to 3 small JPEGs per listing | stored in MongoDB, max 250 KB each |
| `orders` | orders with their history, delivery and handover code | unique order `code` |
| `payments` | payment records | records only, no money moves |
| `ratings` | farmer's rating of a buyer | one per order per rater; can be hidden by an admin |
| `shops` | a buyer's shop profile and location | one per buyer |
| `market_prices` | Kalimati prices by item and Nepali (BS) date | `crop_group` links an item to a crop |
| `crop_reports` | farmers' crop problem reports (text) | admin marks reviewed, needs details or referred |
| `guides` | crop guidance written by the admin | one per crop |
| `input_shops` | input-shop directory entered by the admin | can be made inactive |
| `crop_practices` | variety groups from a verified book: planting time per zone (text as printed + months), fertilizer and seed per ropani, source, page, checked/published | unique (crop, varieties); farmers see published rows only (25 Nov 2026) |
| `crop_problems` | diseases and pests from a verified book: symptoms, cause, harm, care, medicines (dose as printed, registration, WHO hazard class, held or not), source, page, checked/published | unique `key` (e.g. `tomato-T1`); farmers and buyers see published items only, never a held medicine (2 Dec 2026) |
| `input_orders` | farmers' input requests to a shop, with their history | code `IN1001`…; the admin updates the status (25 Nov 2026) |
| `admin_activity` | log of admin actions | every action on money, deliveries or ratings |
| `otps` | one-time codes (hash only) | removed automatically after expiry |
| `used_proofs` | proof tokens already used | removed automatically after 1 hour |
| `remember_tokens` | "keep me logged in" tokens (hash only) | removed automatically after expiry |
| `counters` | running numbers for order and input-request codes | |

Money is stored as whole paisa (Rs 60.50 is `6050`) and quantities as whole hundredths of a unit (12.5 kg is `1250`), so no rounding errors build up. See `app/money.py`.

Listing units are `kg`, `crate` and `quintal`. Price units are `kg`, `dozen` and `piece`. Crate size is still undecided.

## Order and payment steps

Order status (from `app/order_rules.py`):

```
requested --accept--> accepted --deliver--> delivered --(confirmed + fully paid)--> completed
    |                     |
    +--reject--> rejected |
    +--cancel--> cancelled <--cancel--+
```

- Stock is reserved as soon as the buyer requests. Rejecting or cancelling puts it back on the listing.
- Before the farmer answers only the buyer can cancel. After accepting, either side can cancel, but only if no payment is recorded.
- To record a delivery the farmer types the buyer's 6-digit handover code. If the buyer cannot show it, an admin can record the delivery (logged).
- After delivery the buyer confirms or disputes. An admin settles disputes (logged).
- The order becomes `completed` by itself when the delivery is confirmed and the confirmed payments cover the amount due.

Payment status:

```
recorded --confirm--> confirmed --void (admin only)--> voided
    +-----reject----> rejected
    +-----void------> voided
```

Recording means someone wrote down that money changed hands. Only the person who received the money can confirm it, and only confirmed payments reduce what the buyer owes. Methods: cash, bank transfer, eSewa, Khalti, other. Moving money online is not built.

## Security design

| What | How |
|---|---|
| Passwords | scrypt hashes only (`app/security.py`) |
| Login token | signed JWT (HS256), valid 7 days by default (`ACCESS_TOKEN_MINUTES`). Needs `JWT_SECRET` of 32+ characters or login is switched off |
| Roles | read from the database on every request, not trusted from the token |
| Wrong passwords | 5 per 15 minutes, then blocked for a while |
| Login | password only (since 3 Dec 2026). With `LOGIN_EMAIL_CODE=true`: password, then a 6-digit code emailed to the account, skipped for "keep me logged in" and accounts with no email |
| One-time codes | hash only, valid 10 minutes, 5 wrong tries cancel the code, 60 seconds between codes, 5 per hour per address, a proof works once |
| Keep me logged in | 30-day token, stored as a hash, replaced each time it is used, cancelled by logout, password reset or number change |
| Admin accounts | cannot be created through the API; only with `app.scripts.create_admin` |
| Privacy | listing locations shown to others are rounded to about 1 km unless the farmer chose to share the exact one; nearby shop searches show no phone numbers; the other side's phone is shown only once an order is accepted |
| Leaf-scan photos | processed in memory and never stored; JPEG only, max 250 KB, max 20 scans per hour per farmer |
| Headers | `nosniff`, `no-referrer`, and `Cache-Control: no-store` on every `/api/` answer |

Not done yet: HTTPS, SMS delivery, encrypted token storage in the Flutter app (`shared_preferences` is used for now).

## Settings

Settings are read from `1_backend_server/.env` (template: `1_backend_server/.env.example`) by `app/config.py`.

| Setting | Use |
|---|---|
| `MONGODB_URI`, `MONGODB_DB` | database connection |
| `JWT_SECRET`, `ACCESS_TOKEN_MINUTES` | login tokens |
| `KALIMATI_URL`, `COLLECTOR_CONTACT` | price collector |
| `STALE_AFTER_HOURS` | prices older than this are marked stale (default 48) |
| `CORS_ORIGINS` | browser addresses allowed to call the API (needed for Flutter web) |
| `OTP_DELIVERY`, `SMS_TOKEN`, `SMS_SENDER`, `SMS_URL` | how phone codes are sent (`console` by default: written to the backend log). `sparrow` and `aakash` SMS are written but not tried with a real account |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | email codes; empty means codes go to the backend log |
| `SERVE_WEB_DIR` | folder of the Flutter web build to serve next to the API (empty = off); `phone_test.sh` uses it for the https phone link |
| `OSRM_URL` | your own OSRM server. Empty means the free public demo server (light use only). A value set in the terminal wins over `1_backend_server/.env` |

## External services

| Service | Used for | Notes |
|---|---|---|
| MongoDB Atlas (free M0) | the database | your IP must be listed under Network Access |
| kalimatimarket.gov.np | daily wholesale prices | no API (Kalimati, Nov 2026); public pages read slowly; written permission not received |
| OSRM public demo server | road distance and driving time | falls back to straight-line distance if it does not answer; live call works since 24 Nov 2026 (`routing.py` checks the certificate with the `certifi` bundle) |
| OpenStreetMap tiles | maps in the app (flutter_map) | public tile servers are for light use only (OSM tile policy); a bigger roll-out needs its own tile provider |
| OpenStreetMap Nominatim | place search in the Flutter map picker (`/api/places/search`) | at most one call a second, answers cached by the backend |
| Phone location (geolocator) | "My location" in the Flutter app | installed app asks permission; a phone browser allows it only on https or localhost, so not on the plain-http Wi-Fi test link |
| Esri Clarity (to zoom 17) and World Imagery (zoom 18), with place names | satellite view on the maps (default); Clarity is an Esri beta service | free use with the credit shown; for a public launch use a key (ArcGIS Location Platform) via `--dart-define=KRISHAK_SATELLITE_TILES=...` |
| OpenStreetMap district borders | Ilam and Jhapa outlines in `5_data_and_sources/geo/` (pilot area check, border on maps) | fetched once on 25 Nov 2026; ODbL |
| Google Maps (link only) | "Directions in Google Maps" opens the Google Maps app or site | no Google key, nothing sent from the server |
| Gmail SMTP | login and sign-up codes | needs a Gmail app password; not set up yet |
| Google Colab | training the scan model | free GPU has a daily limit |
