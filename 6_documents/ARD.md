# KRISHAK SATHI: ARCHITECTURE REQUIREMENTS DOCUMENT (ARD)

Written 3 Dec 2026, from the code as it is now.
Markdown copy of `ARD.txt`, made 8 Dec 2026. The content is the same; only the file name and layout changed.

This document says HOW the system is built and WHY each choice was made. WHAT the product must do is in [PRD.md](PRD.md).
The detailed, day-to-day description (folders, collections, settings) is in [ARCHITECTURE.md](ARCHITECTURE.md), and every API
address is in [API.md](API.md). Test results are in [STATUS_AND_TEST_CHECKLIST.md](STATUS_AND_TEST_CHECKLIST.md).

---

## 1. Overview

The system has four parts:

```
Flutter app  --->  FastAPI backend  --->  MongoDB Atlas database
                        |
                        +--> Kalimati price agent (reads the public Kalimati website)
                        +--> outside services: Gmail (email codes), OSRM (road distance),
                             OpenStreetMap / Nominatim (maps, place search), Open-Meteo (farm height),
                             ONNX leaf-scan models (run inside the server)
```

- The app only talks to the backend, over HTTP with JSON. It never touches the database.
- The backend holds all the rules (who may do what, order steps, money, pilot area).
- On a Mac, `start_krishak.sh` builds the web version of the app and one server on port 8000 serves both the app and the API.

**Style:** client-server, three layers (screens / API and rules / data). One backend, one database, one app.

## 2. Technology choices and reasons

| Part | Choice | Why |
|------|--------|-----|
| App | Flutter (Dart) | One code base for Android, iOS and web. Approved by the supervisor on 2 Dec 2026 (replaced the first Streamlit app). |
| App packages | go_router, provider, http, flutter_secure_storage, flutter_map, geolocator, image_picker, image | Screen navigation, app state, API calls, safe storage of the login token, maps, phone location, photos. |
| Backend | Python, FastAPI, Uvicorn | Fast to write, automatic request checking, automatic API docs, easy to test. |
| Request checking | Pydantic | Every request is checked before it is used. |
| Settings | pydantic-settings, `.env` file | Secrets stay out of the code. |
| Database | MongoDB Atlas (free M0), pymongo | Flexible documents, free cloud hosting, works well with JSON from the app. |
| Leaf scan | PyTorch in Google Colab and on the Mac, exported to ONNX, run with onnxruntime | Free GPU for training; ONNX runs small and fast inside the server with no PyTorch needed. |
| Maps | OpenStreetMap, Esri satellite, flutter_map | Free (with credit), no Google key needed. |
| Road distance | OSRM public server | Free; falls back to straight-line distance. |
| Email codes | Gmail SMTP with an app password | Free; works today (tested 2 Dec 2026). |
| Tests | pytest + httpx, flutter test, smoke-test script | Unit tests with no database, screen tests with a pretend backend, end-to-end check on Atlas. |

## 3. Backend structure

| Item | Purpose |
|------|---------|
| `main.py` | starts the app, CORS, safe headers, health checks |
| `config.py` | all settings, read from `1_backend_server/.env` |
| `routers/` | one file per area: auth, otp, listings, photos, orders, payments, ratings, offers, shops, nearby, map_view, prices, price_dashboard, guidance, crop_problems, extras, input_orders, complaints, notifications, scan, admin |
| `*_schemas.py` | shapes of requests and answers, with checks |
| `*_rules.py` | business rules in plain Python (no FastAPI), so they are easy to unit-test |
| `money.py` | exact money and quantity sums |
| `geo.py`, routing | distances; `listing_rules.district_at` checks the pilot-area borders |
| `security.py` | password hashing, login tokens, wrong-password limit |
| `otp.py`, `notify` | one-time codes and email sending |
| `audit.py` | admin activity log |
| `scan_engine.py` | loads and runs the leaf-scan models |
| `kalimati/` | price page reader, history reader, price agent |
| `scripts/` | create_admin, check_db, smoke_test, load_guidance, set_email and others |

**Requirement:** business rules must not depend on the web framework. New rules go in a `*_rules.py` file.

## 4. Data design

**Database:** `krishak_sathi` on MongoDB Atlas. Main collections:

users, listings, listing_photos, orders, payments, ratings, shops, market_prices, crop_practices, crop_problems, guides, input_shops, input_orders, crop_reports, admin_activity, otps, remember_tokens, used_proofs, counters.

**Rules for data:**

- Money is stored as whole paisa (Rs 60.50 is stored as 6050). Never as a decimal number.
- Quantities are stored as whole hundredths of a unit (12.5 kg is stored as 1250).
- Codes and "keep me logged in" tokens are stored only as hashes, and are removed after they expire.
- Book-based guidance rows carry the source and page number, and a checked/published flag.
- Database indexes are created when the backend starts.

## 5. Order and payment flow

The order steps are a table in `app/order_rules.py`, not scattered checks:

```
requested -> accepted -> delivered -> completed
requested -> rejected
requested or accepted -> cancelled (only if no payment is recorded)
```

- Stock is reserved when the buyer requests, and returned on reject or cancel.
- Delivery needs the buyer's 6-digit handover code (or an admin, which is logged).
- The order completes by itself when delivery is confirmed and confirmed payments cover the amount.

**Payments:** recorded -> confirmed (or rejected / voided). Only the person who received the money confirms. No payment gateway exists, on purpose.

## 6. Security requirements

| Area | Requirement |
|------|-------------|
| Passwords | scrypt hashes only. |
| Login token | signed JWT (HS256), 7 days by default; `JWT_SECRET` must be 32+ characters. |
| Roles | read from the database on every request, never trusted from the token. |
| Admin accounts | only made with the create_admin script, never through sign-up. |
| Wrong passwords | 5 per 15 minutes, then blocked for a while. |
| One-time codes | 6 digits, valid 10 minutes, 5 wrong tries cancel it, limits per hour, never printed or logged. |
| Privacy | locations rounded to about 1 km; no phone numbers in nearby searches; the other side's phone shown only after an order is accepted; scan photos never stored. |
| Audit | every admin action on money, deliveries or ratings goes to `admin_activity`. |
| Secrets | only in `1_backend_server/.env`, never in code or chat; `.env.example` lists the names. |
| Certificates | certificate checking stays on (certifi bundle); never switched off. |
| Not done yet | HTTPS hosting, SMS delivery. |

## 7. Outside services and how we treat them

| Service | How we use it |
|---------|---------------|
| Kalimati website | No API. The agent checks the public page hourly in the morning until today's list is in, then every 6 hours. History is read one day per request, at least 20 seconds apart. Backs off 24 hours if Kalimati refuses. Written permission not yet received. |
| OSRM | Public demo server, light use only. Straight-line distance if it does not answer. |
| OpenStreetMap | Map tiles and place search, light use, at most one search a second, answers cached. |
| Esri satellite | Free with the credit shown; a public launch needs its own key. |
| Open-Meteo | Farm height from its location, used to pick the zone. |
| Gmail SMTP | Email codes, with a Gmail app password. |
| Google Colab | Training the scan model (free GPU, daily limit). |

**Requirement:** if an outside service fails, the app must still work (old prices stay, straight-line distance, "scan not ready" message).

## 8. Leaf-scan design

- Training happens outside the app (`4_leaf_scan_model/`): Colab for the all-crops model, the Mac for tomato.
- All-crops model: MobileNetV3-small, 50 classes, 0.965 test accuracy on lab-style photos.
- Tomato model: EfficientNet-B0, lab and field photos, 44% on photos from places it never saw.
- Data: PlantVillage, Mendeley Data sets (CC BY 4.0), iBean (MIT). Credits kept in the README.
- Each model is exported as an `.onnx` file plus a labels file holding its SHA-256. The server refuses a model file that does not match.
- Answers are hints with a confidence level, never a diagnosis. Max 20 scans per hour per farmer.

## 9. App structure (Flutter)

| Path | Purpose |
|------|---------|
| `lib/api/api_client.dart` | every call to the backend |
| `lib/state/app_state.dart` | who is logged in, language, keep me logged in |
| `lib/router.dart` | screens and the bottom menu |
| `lib/features/` | one folder per area (orders, listings, guide, admin, scan, ...) |
| `lib/i18n/` | screen text; `texts.g.dart` is generated from `tool/texts/i18n*.py` |
| `test/` | screen tests with a pretend backend |

**Bottom menu, 5 tabs per role:**

- Farmer: Home, Sell, Orders, Guide, Profile
- Buyer: Home, Browse, Orders, Pay, Profile
- Admin: Home, Users, Prices, Reports, More

**Requirement:** all screen text exists in both English and Nepali; the export script refuses to write if one is missing.

## 10. Deployment (today)

- Runs on the student's Mac: `bash start_krishak.sh` (port 8000), `bash stop_krishak.sh`.
- Phones on the same Wi-Fi: `bash phone_test.sh start` (gives an https link, needed for "My location").
- Database in MongoDB Atlas; the Mac's IP must be allowed under Network Access.
- Not yet: an online server with HTTPS, a release build for the Play Store or App Store.

## 11. Testing approach

- Backend unit tests (pytest) with a fake database, so no internet is needed.
- Flutter screen tests with a pretend backend.
- Smoke test: end-to-end checks against the running server and the real Atlas database.
- Hand tests in a browser at phone size (375 x 812), and on the Android emulator.

**Latest recorded results (2 Dec 2026):** 295 backend tests passed, smoke test 196 passed and 0 failed.
**Flutter screen tests:** 59 passed (3 Dec 2026).
**Not yet:** a real farmer's phone, iOS, a real leaf photo from the pilot area.

## 12. Known limits

- No HTTPS, no SMS, no online payment, no release app.
- Public map and route servers are for light use only.
- Scan accuracy on real Ilam/Jhapa leaves is unknown and will be lower than the test numbers.
- Guidance rows from the book are loaded but not yet checked and published by the admin.
