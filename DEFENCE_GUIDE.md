# Krishak Sathi: mid-term defence guide

A farmer support and direct market platform for small vegetable farmers in **Ilam and Jhapa** (Koshi Province, Nepal).
Farmers list their harvest; buyers and shop owners order it directly; everyone sees Kalimati wholesale reference prices,
a crop guide taken from a government book, input shops, and maps.

Final-year BIT (Hons.) project, Lincoln University College. Written for the mid-term defence (updated 27 Nov 2026; on 2 Dec 2026 the app became Flutter only and the tomato
disease and pest guide was added; on 3 Dec 2026 bargaining, buyers rating farmers and reports were added).

**Labels used everywhere in this project:** **Baseline** = in the approved synopsis · **Proposed** = added later, needs
supervisor approval · **Implemented** = code written · **Tested** = checked by running it (where, how, when) ·
**Pending** = not built.

---

## 1. Where everything is (folder map)

The top folders are numbered in the order to present them.

| Folder | What it is | Open this first |
|---|---|---|
| `1_backend_server/` | The **server (API)**: every rule, the database, security, prices, maps, scan model. Python, FastAPI, MongoDB Atlas. | `app/main.py` (all parts wired together), `README.md` |
| `2_mobile_app_flutter/` | The **app** (Android, iPhone, web). Flutter/Dart. The only app since 2 Dec 2026 (supervisor approved). All screen text in `tool/texts/`. | `lib/main.dart`, `lib/navigation/screens.dart` (every screen per role) |
| *(no 3)* | The first app, written in Streamlit (Python), was folder 3. It was removed on 2 Dec 2026 after the supervisor approved Flutter. | |
| `4_leaf_scan_model/` | **Training** of the leaf-scan model (Google Colab notebook + scripts). *Proposed.* | `README.md` (datasets, licences, results) |
| `5_data_and_sources/` | **Data and where it came from**: Kalimati prices, crop-guide rows from the book, the book PDF, district borders, input-shop lists. | each subfolder has a `README.md` with its source |
| `6_documents/` | Project documents: status and test checklist, supervisor approval list, API list, architecture. | `STATUS_AND_TEST_CHECKLIST.md`, `SUPERVISOR_APPROVAL_LIST.md` |
| `logs/` | Server and app logs written while running (not part of the code). | |
| `start_krishak.sh`, `stop_krishak.sh` | Build the web version of the app if it changed, then start one server for the API and the app on http://localhost:8000; stop it. | |
| `phone_test.sh` | Run the phone app for phones on the same Wi-Fi (secure https link). | |

Inside the server (`1_backend_server/app/`), files are named by what they do:

| Kind of file | Examples | Meaning |
|---|---|---|
| `routers/*.py` | `orders.py`, `listings.py`, `map_view.py` | the web addresses (API endpoints) the apps call: **127 endpoints** (4 Dec 2026, counted from the API description) |
| `*_rules.py`, `money.py`, `geo.py` | `order_rules.py`, `offer_rules.py`, `complaint_rules.py`, `listing_rules.py`, `zone_rules.py`, `practice_rules.py`, `farm_rules.py` | the **business rules**, plain Python with no web code, so they are easy to test |
| `*_schemas.py` | `order_schemas.py`, `listing_schemas.py` | the **shape and checks** of data coming in and going out (Pydantic) |
| `security.py`, `otp.py`, `deps.py` | | passwords, login tokens, one-time codes, roles |
| `kalimati/` | `parsing.py`, `backfill.py`, `agent.py`, `english_names.py` | reading Kalimati market prices; the price agent; Kalimati's English item names |
| `scripts/` | `smoke_test.py`, `create_admin.py`, `load_guidance.py` | tools run by hand |
| `../tests/` | `test_order_rules.py`, `test_offer_rules.py`, … | **389 automated tests** (3 Dec 2026) |

---

## 2. How the parts fit together (architecture)

```
        Flutter app (2_mobile_app_flutter/)
        Android / iPhone / web browser
                     |
                     |  HTTPS/HTTP + JSON          (the app never touches the database directly)
                     v
           ┌──────────────────────────────┐
           │  Server: FastAPI (Python)     │  rules, security, roles, audit log
           │  1_backend_server/app/        │  scan model (ONNX Runtime)
           └──────────────┬───────────────┘
                          │ PyMongo
                          v
                 MongoDB Atlas (cloud database, 19 collections)

 Outside services the server or app uses:
   Kalimati market website (prices, read slowly) · OpenStreetMap tiles + Nominatim (map, place search)
   Esri World Imagery / Clarity (satellite photos) · Open-Meteo (farm height) · OSRM (road distance)
   Google Maps (only a "directions" link opened on the phone)
```

**Why this design:** one server holds every rule, so the app cannot cheat (for example, the
server, not the app, decides who may accept an order). The rules are in small plain-Python files so they can be
tested without a database. The database is in the cloud (MongoDB Atlas free tier), so every phone and browser shares it.

**Database collections (19):** `users`, `listings`, `listing_photos`, `orders`, `payments`, `ratings`, `shops`,
`market_prices`, `crop_practices`, `crop_problems`, `guides`, `input_shops`, `input_orders`, `crop_reports`, `admin_activity`,
`otps`, `used_proofs`, `remember_tokens`, `counters`.

---

## 3. Technology used and why

| Part | Technology (version) | Why |
|---|---|---|
| Server | Python 3.13, **FastAPI** 0.165, Uvicorn, **Pydantic** 2.14 | fast to write, checks every input automatically, makes the API list itself |
| Database | **MongoDB Atlas** (free cloud), **PyMongo** 4.20 | flexible records (listings, orders with history), free hosting, reachable from phones |
| App | **Flutter** 3.44 (Dart): go_router, provider, http, flutter_map 8, geolocator, image_picker, flutter_secure_storage, url_launcher | one code base for Android, iPhone and web. Replaced the first Streamlit web app (supervisor approved, 2 Dec 2026) |
| Leaf scan | **PyTorch** (training in Google Colab), **ONNX** + **ONNX Runtime** (on the server) | small model trained for free on a GPU, runs on an ordinary server without PyTorch |
| Security | `hashlib.scrypt` (passwords), **PyJWT** 2.15 (HS256 tokens), HMAC-SHA256 (codes) | standard, built-in or well-known libraries |
| Tests | **pytest** (server), **flutter_test** (app), a smoke test against the real server | prove the rules and screens work |

---

## 4. How each part works (mechanisms)

Each part lists: what it does → how → where in the code → how it was tested.

### 4.1 Accounts, roles and security (Baseline accounts; extra security Proposed)
- **Three roles:** farmer, buyer (shop owner), admin. The role is read from the **database on every request**, not from
  the login token, so a changed or suspended role takes effect at once (`app/deps.py`, `require_roles`).
- **Passwords** are never stored; only a salted **scrypt** hash (`app/security.py`).
- **Login:** the right password is enough (since 3 Dec 2026; a code at every login annoyed users). A **6-digit code sent by email**
  is needed at sign-up (proves the email is real), forgot password and change number; the login code can be switched back on
  with `LOGIN_EMAIL_CODE=true`. Codes are stored only as an
  HMAC-SHA256 hash, expire in 10 minutes, allow at most 5 wrong tries, and only the newest code works (`app/otp.py`). The email is in English and
  Nepali, sent as "Krishak Sathi" over TLS with the server's certificate checked; the code is never written to the log
  (`app/notify.py`). Real sending is *Tested (2 Dec 2026)*: codes go
  from the project's Gmail (app password saved with `app.scripts.set_email`) to the user's own inbox.
- **Access token:** a signed **JWT (HS256)** with an expiry. **"Keep me logged in"** uses a separate one-time token,
  stored only as a SHA-256 hash and replaced on every use; on phones it is kept in the phone's secure storage.
- **Admins cannot sign up** through the app; they are created with `app.scripts.create_admin`.
- Suspended users are told why. Every admin action on money, deliveries, ratings and data is written to
  `admin_activity` (`app/audit.py`).
- Tested: unit tests (`test_security.py`, `test_otp*.py`, `test_suspended.py`), smoke test.

### 4.2 Harvest listings (Baseline)
- Farmers add a harvest: crop (the 5 approved crops: tomato, potato, cauliflower, cabbage, green beans), variety,
  quantity, unit, price, ready date, district, place, up to **5 photos** (3 until 3 Dec 2026; shrunk to JPEG on the phone
  first). Each photo shows when it was added ("Photo added today"), taken from the photo's database id, so buyers know
  it is fresh. No video: it would fill the free 512 MB database quickly. *Proposed.*
- **Money is stored as whole paisa** and quantities as whole hundredths, never as decimals that round wrongly
  (`app/money.py`).
- **Privacy:** other people see a farm's place **rounded to about 1 km** (2 decimal places) unless the farmer chose to
  share the exact place (`listing_rules.approximate`, `routers/listings.py::to_out`).
- Statuses: draft → active ⇄ paused → closed (`ALLOWED_TRANSITIONS` in `listing_rules.py`).
- Tested: `test_listings.py`, smoke test, browser.

### 4.3 Orders, handover code and delivery (Proposed: order steps)
- Every step follows **one table** in `app/order_rules.py`:
  `requested → accepted / rejected / cancelled`, `accepted → delivered / cancelled`, `delivered → completed`.
  Only the buyer can withdraw before the farmer answers; after acceptance either side can cancel.
- **Handover code:** a 6-digit code made from an HMAC of the order id; the buyer shows it, the farmer types it when
  delivering, so a delivery cannot be faked (`otp.py`). Wrong codes are refused.
- The buyer confirms or disputes the delivery; an admin can resolve disputes (logged).
- Reserved quantity: an order reserves stock so a listing is never oversold.
- Tested: `test_order_rules.py`, smoke test (full path to completed), browser on 24 Nov 2026.

### 4.4 Payments: records only (Proposed)
- **No money moves through the app** (a deliberate scope rule). The app only **records** that money changed hands
  (cash, bank transfer, eSewa, Khalti, other); the person who **received** it **verifies** it; only verified payments
  reduce what is owed (`PAYMENT_TRANSITIONS` in `order_rules.py`). "Processing" (moving money online) is not built.

### 4.5 Ratings and updates (Proposed)
- After delivery the farmer rates the buyer (1–5 stars, comment); a buyer's reputation is the average. One rating per
  order (database unique index); the server tells the app which orders are already rated (`rated_by_me`).
- Since 3 Dec 2026 the buyer also rates the farmer, once the buyer has confirmed the delivery (`app/rating_rules.py`).
  The farmer's average shows on every listing card, and "What buyers say about this farmer" shows a few recent
  comments without buyer names (`GET /api/farmers/{id}/reputation`).
- **Updates (bell):** a feed of what the other side did on your orders and payments (`app/feed.py`).

### 4.6 Market prices from Kalimati (Baseline)
- Kalimati **has no API** (Kalimati told the student, Nov 2026). The server reads the **public price page** like a
  browser: it gets the page's form token, asks for one date, and reads the price table (`app/kalimati/`).
- It waits **at least 20 seconds between requests**, because the site warns that fast callers may be blocked.
- **History:** 362 market days (26 Nov 2025 – 25 Nov 2026), **37,562 prices**, saved to the database and to
  `5_data_and_sources/kalimati/kalimati_prices.csv`; resumable via `fetch_log.csv` (`app/kalimati/backfill.py`).
- **Today's prices: the price agent** (Proposed, Implemented 3 Dec 2026; `app/kalimati/agent.py`, rules in
  `agent_rules.py`). Every hour in the morning (06:00–14:00 Nepal time) until today's list is in, then every 6 hours;
  fills days missed while the server was off (20 s apart, at most 7 per visit); after a refusal (HTTP 403/429) it leaves
  Kalimati alone for 24 hours. Every visit is logged (`price_agent_runs`). The old one-year history may be removed only
  after 14 good days in a row (`app/scripts/remove_price_history.py` refuses before that).
- **Exact prices per variety** (3 Dec 2026): the app shows every Kalimati variety with its own lowest, highest and
  average, and its change against its own previous market day. There is no combined "crop price", because Kalimati
  never publishes one.
- Kalimati item names (Nepali) are linked to the 5 crops, e.g. green beans = घिउ सिमी (लोकल/हाइब्रीड).
- **English names** (Proposed, 3 Dec 2026): in English the app shows Kalimati's own English names (from its English
  page), paired with the Nepali rows only where both pages show identical prices (`app/kalimati/english_names.py`,
  `5_data_and_sources/kalimati/item_names_en.csv`). We do not translate the names ourselves.
- **My main crops** (Proposed, 3 Dec 2026): each user keeps their own list of **at most 5** on the price screen (the 5
  crops by default; to add any of Kalimati's ~112 items, first remove one with its star; other items get the closest
  emoji picture, `lib/widgets/item_art.dart`), saved on the account (`/api/me/price-picks`,
  rules in `app/price_pick_rules.py`) or on the device when not logged in. **Only for following prices:** selling,
  guidance and the scan stay the 5 approved crops. The Up / Down / Same box counts **all** Kalimati items of the day,
  each against its own previous market day; tap a box to list them (`app/price_changes.py` works the changes out in
  2 database requests instead of one per item).
- **Item detail page** (Proposed, 4 Dec 2026): tapping any row on All items opens the same card a main crop gets
  (average, change, previous day, lowest/highest, trend chart, star): `PriceItemPage` in
  `lib/features/prices/price_dashboard.dart`, reusing the main-crop card, so there is one design to explain.
- Every price screen says these are **Kalimati wholesale reference prices (Kathmandu), not farm-gate prices**.
- Tested: parser tests (`test_parsing.py`, `test_backfill.py`), dashboard and main-crop tests (`test_price_dashboard.py`,
  `test_price_picks.py`), Flutter screen tests, real run, dashboard in the browser.

### 4.7 Maps, location and the pilot area (Baseline map; extras Proposed)
- **Map tiles:** OpenStreetMap (street map) and **Esri satellite photos** (Esri "Clarity" up to zoom 17, Esri World
  Imagery at zoom 18, the most detail available for Ilam/Jhapa), with place names on top. Drawn at the phone screen's
  real sharpness (`2_mobile_app_flutter/lib/features/map/map_picker.dart`).
- **Place search:** the server asks OpenStreetMap **Nominatim**, at most one request per second, with a cache, and
  keeps only places in Ilam or Jhapa (`routers/map_view.py`).
- **My location:** the phone's GPS (Flutter `geolocator`). It tries the quick Wi-Fi/tower position first, then GPS.
  If location is off or not allowed, a box says so with a button straight to the fix (Turn on location, Allow
  location or Open settings in the installed app; steps for the browser on the web) and Try again (3 Dec 2026).
  Phone browsers allow location only on **https**, so `phone_test.sh` makes a secure test link (tested on the
  student's phone on 26 Nov 2026).
- **Logo = Home:** the Krishak Sathi logo in every title bar opens Home in every account, like a website logo
  (`HomeLogo` in `lib/widgets/common.dart`, 3 Dec 2026).
- **Pilot area, Ilam and Jhapa only:** the real district borders from OpenStreetMap (`5_data_and_sources/geo/`) are
  used to check every saved place with a **point-in-polygon test** (ray casting), allowing 0.5 km at the border
  (`listing_rules.district_at`). The server refuses other districts and places outside; the maps cannot be moved far
  away and draw the yellow border; Ilam/Jhapa buttons jump to each district.
- **Map screen per role:** farmer sees own farms and harvests, buyer shops (about 1 km off, **no phone numbers**),
  input shops; buyer sees the main shop, the other shops ("My other shop") and harvests for sale. **Road distance** by
  OSRM, falling back to straight-line.
  "Directions" opens Google Maps (a link only; no Google key).
- Tested: `test_map_view.py`, `test_listings.py::test_district_at` (places on both sides of the border), smoke test,
  browser, the student's phone.

### 4.8 My farms and farming zones (Proposed)
- A farmer can keep **several farms** (name, district, place, height, zone); one is the **main farm** the Guide's advice
  is for. A farm's map place can be removed or changed (`app/farm_rules.py`, `routers/guidance.py`).
- **Zone** (Terai/besi, mid-hills, high hills) decides planting times. Order of decision: the farmer's own choice →
  height → district (`app/zone_rules.py`). Height is looked up from the place with the free **Open-Meteo** elevation
  service (place rounded to ~1 km before sending). Limits: Terai below 800 m, mid-hills 800–1800 m, from the Koshi
  diary, printed page 101 (settings `ZONE_TERAI_MAX_M`, `ZONE_MID_MAX_M`).

### 4.9 Crop guide and input calculator from a government book (Proposed)
- **Rule:** the app has **no farming numbers of its own**. All numbers come from the **Koshi Province Agriculture Diary
  2083** (प्रदेश कृषि डायरी २०८३), with the **printed page number on every row**.
- **39 rows** for the 5 crops (pages 160–175) copied into
  `5_data_and_sources/guidance/koshi_krishi_diary_2083_vegetables.csv`; unclear cells have a "check note"; empty book
  cells stay empty. Loaded as **drafts**: farmers see nothing until an **admin compares each row with the book** and
  publishes (`app/practice_rules.py`, `scripts/load_guidance.py`). A checking page shows each book page next to its rows
  (`5_data_and_sources/guidance/check_book_rows.html`). *Status: rows loaded, not yet published (waiting for the check).*
- Planting months are read from the book's Nepali month ranges (`zone_rules.parse_months`) and shown as a 12-month strip;
  "plant now" uses today's Nepali month.
- **Calculator:** area in ropani, aana, bigha, kattha, dhur, hectare or m² is converted to ropani (1 ropani = 508.72 m²),
  then multiplied by the book's per-ropani compost, urea, DAP, MoP and seed (`practice_rules.amounts_for_area`).
- Tested: `test_practice_rules.py`, `test_zone_rules.py`, smoke test, browser with test rows (deleted afterwards).

### 4.10 Input shops and input requests (Proposed)
- **Directory** of agrovets/seed/fertilizer shops (admin-entered or CSV import). **41 shops** imported on 26 Nov 2026
  from eSewa's public Koshi Province merchant list (by shop name); phone numbers and places still to be confirmed.
- A farmer can **request inputs** from a shop (items, quantities, pick-up date). Shops have no accounts, so the admin
  passes the request on **by phone** and updates the status (passed on, ready, collected, not available); the farmer
  sees updates in the bell. No prices or money (`app/input_order_rules.py`).

### 4.11 Crop problem reports (Proposed)
- A farmer describes a problem (crop, symptoms, how long) with an optional photo (only the farmer and admins can see
  it); the farm's zone and height are attached; the admin answers with ready-made replies (e.g. "passed to the
  agriculture officer").

### 4.12 Leaf scan (Proposed)
- **Tomato only since 8 Dec 2026 (student's decision).** I am one developer, so I narrowed the scan to tomato. A test
  photo of diseased chilli came back as "Tomato early blight 67 %", because a scan model can only answer with the
  labels it knows. Now the Scan screen shows a "Limit of this scanner" notice before any photo, offers only Tomato,
  and the server refuses every other crop (`scan_crop` in `1_backend_server/app/scan_engine.py`; `SCAN_CROPS = ["tomato"]`).
  The all-crops model below is kept only as a fallback if the tomato model is missing, and then only its tomato labels are used.
- **"Fairly sure" only for proven diseases (8 Dec 2026).** On 7 301 field photos the model never trained on, it named
  Septoria 402 times for 233 real Septoria photos, and its "fairly sure" early-blight answers were right only 31 % of
  the time. Now only healthy, late blight and leaf curl virus (right 75 %+ when sure) may be "fairly sure"; "fairly sure"
  answers right 70 % → 79 % (checked honestly, each set judged by a list chosen on the others). Reasons and the full
  improvement plan (more field photos, balanced training, bigger input, what to avoid): `4_leaf_scan_model/IMPROVEMENT_PLAN_2026-12-08.md`.
- **New tomato model, 9 Dec 2026 (installed, the one the app uses now).** DINOv2 ViT-S/14 (a picture network from
  Meta, Apache 2.0 licence, pre-trained on 142 million pictures without labels) fine-tuned on this Mac on 30,843 tomato
  photos from 13 open sets (`4_leaf_scan_model/tomato_work_v7`). How I measured it:
  - **Leave-one-set-out on 8 places** (train without one whole photo set, test on it): **51 % right on average**
    (36–63 % per place). The 3 Dec EfficientNet-B0 model scored 43.6 % on the 5 places it was tested on; the new one 52.8 %
    on the same 5.
  - **85 new web photos** (iNaturalist and Wikimedia, chosen by fixed rules, checked by eye to show a leaf and checked
    not to be copies of our photos): 47 % right, the true disease in the top 3 for 73 % (old model 41 % and 59 %).
  - "Fairly sure" is now allowed only for healthy and yellow leaf curl; checked honestly it is right about 90 % of the
    time on new places. Late blight left the list (right only 55 % when sure).
  - 83 % on held-back photos from the same places it trained on: an easier test (same farms and cameras), not the
    number to quote.
  - My goal was 80 % on a new place; **not reached**. The next step is our own labelled photos from Ilam and Jhapa.
  Details: `4_leaf_scan_model/IMPROVEMENT_PLAN_2026-12-08.md` section 7.
- **Model:** MobileNetV3-Small (pre-trained on ImageNet) **fine-tuned** (transfer learning) on open leaf-disease photos,
  224×224 pixels, 8 rounds (first 2 train only the new last layer). **50 classes, 11 crops, test accuracy 0.965** on
  lab-style photos (`4_leaf_scan_model/train_crop_scan.py`, notebook for Colab).
- Exported to **ONNX** and run on the server with **ONNX Runtime** (`1_backend_server/app/scan_engine.py`,
  `models/crop_scan.onnx`; the file's SHA-256 is recorded in `crop_scan_labels.json`).
- The app shows **"possible problem" hints with a confidence level, never a diagnosis**, and links to the crop guide or
  a crop report. Since 2 Dec 2026 a tomato guess the book has advice for (blights, mosaic, leaf curl) also links to
  "What the book says" (4.16).
- **Honest limits:** training photos come from Bangladesh, Sri Lanka and labs, not Ilam, so real accuracy is lower.
  Test on 2 Dec 2026 with 3 tomato field photos from Wikimedia Commons (early blight, late blight, mosaic): the right
  top guess for 0 of 3 when the crop is not given, 1 of 3 when it is (at 34 %); none reached "likely"
  (`5_data_and_sources/tomato/scan_test_web/`).
- Tomato-only model (installed 3 Dec 2026, second version, **Implemented, Tested, installed**): EfficientNet-B0 trained on this Mac on lab and field photos (PlantVillage, PlantDoc, Pakistan, Netrokona, Tuta, and two more Bangladesh sets: Rachin & Likhon, Hossain et al.), 11 labels including **leaf miner** (now from three places). Used when the farmer picks Tomato. Leave-one-set-out on **five** places (a whole photo set never trained on): **43 % right on a new place** (the 2 Dec model on the same five places: 36 %; the all-crops model 20–24 %); when it says "likely" it opens the wrong book page on 2.5 % of photos (2 Dec model 5.0 %). In a new place it finds only 26–56 % of leaf-miner leaves and calls some other diseased leaves "leaf miner". Healthy-or-not on 941 Bangladesh photos never trained on: 96 % (old 61 %). Leaving leaf miner out scored 46 % but was confidently wrong more often (5.7 %), so it was not installed. Details: `4_leaf_scan_model/README.md`. Same 3 web photos: late blight right
  ("likely", 72 %), early blight "cannot tell", mosaic called Septoria ("unsure", no book link). Details:
  `4_leaf_scan_model/README.md`, `4_leaf_scan_model/loso/report.md`, `export_tomato_v2/server_test.md`.

- **Automatic crop check** (experiment, Proposed, **not in the app**; supervisor list item 17): BioCLIP plus a small
  trained layer tries to tell which crop a leaf photo shows, so a chilli leaf is not sent to the tomato model. Tested
  on 3 Dec 2026 by leaving one photo set out at a time (53 sets, 26 crops): real tomato leaves accepted 86 %; other
  crops' leaves wrongly called tomato 14 %, but chilli 52 % and brinjal 58 %, so it needs more chilli and brinjal
  leaf photos first. While checking the photos: 850 iNaturalist photos were the wrong plant (name search returns
  related plants) and are skipped; the Pakistan and PlantDoc tomato sets share about 37 photos, ; re-tested
  without them: 44 % (was 43 %), so the score was not flattered. Details: `4_leaf_scan_model/README.md`.

### 4.13 Languages (Proposed)
- All screen text is in **English and Nepali**, in one place (`2_mobile_app_flutter/tool/texts/i18n*.py`), copied into
  the app by `tool/export_strings.py` (1168 texts per language on 4 Dec 2026), which refuses when a text, key or {placeholder} is
  missing in one language. The Nepali is a **first draft** that
  needs a Nepali speaker's review. A Nepali font (Noto Sans Devanagari) is bundled for the web.

### 4.14 Admin
- Overview numbers, users (suspend/reactivate with a reason), orders needing attention, disputes, crop reports, crop
  guide (book table, publish after checking), input-shop directory, input requests, prices (manual entry), map, and the
  **activity log** of every admin action.
- Tabs since 4 Dec 2026: Home, **To do**, Users, Prices, More. **To do** holds everything to act on in one page with
  tabs at the top: Orders (needing attention), Complaints, Crop reports, Input requests. Home tiles and "Needs
  attention" notes open the right list (the unpaid note opens the unpaid orders). More is grouped: Information you
  publish, See what users see, Records and account.

### 4.15 Testing on phones
- `bash phone_test.sh start` builds the phone app for the web and starts: the server, an **https link**
  (`https://<Mac's Wi-Fi address>:5443`, test certificate made on the Mac) and the old http link (which sends phones to
  the https one). Each build has a version number; an open app reloads itself when a newer version exists.

### 4.16 Tomato diseases and pests from the book (Proposed, 2 Dec 2026)
- **Tomato first:** tomato is finished properly before the other four crops. 8 diseases and pests (blight, mosaic,
  leaf curl, wilt, root knot, leaf miner *Tuta absoluta*, fruit borer, *Spodoptera*) and 11 medicine choices copied by
  hand from the Koshi Province Agriculture Diary 2083 (printed pages 221-224 and 251-252), with the page on every item
  (`5_data_and_sources/tomato/`, page pictures in `check_pages/`).
- **Medicine check:** every active ingredient was looked up in Nepal's registered pesticide list 2081 (PQPMC) and the
  banned list. None is banned. The WHO hazard class from the list is shown as a coloured label. The book's Bt dose
  (1% WP) differs from the only registered strength (0.5% WP), so it is **held**: the admin sees it with the reason,
  farmers and buyers never do (`app/problem_rules.py`).
- **Same rule as the crop guide:** rows load as drafts; the admin compares each with the book page, switches on
  Checked, then Published (publishing an unchecked item is refused); every step is in the activity log.
- **What farmers see:** symptoms, why it happens, what it harms, what to do without medicine, bio options, then the
  medicines as choices ("use one, not all") with the dose exactly as printed, registration and hazard; safety steps;
  "a guide, not a diagnosis".
- **Honest limits:** the book gives the same advice for all of Koshi Province (no separate Ilam/Jhapa advice), and no
  waiting time before harvest or fertilizer against disease; those cells are left empty, not filled in. The rows are
  not yet checked or published by the admin.

### 4.17 Bargaining with price offers (Proposed, 3 Dec 2026)
- **Why:** farmers often list close to the Kalimati price, so buyers want to bargain. The student first thought of calls
  and messages; the app uses **structured offers with a short note** instead of free chat: every price is recorded,
  easy to check, and the same for everyone; phones show (with a Call button) only once a price is agreed. Messages
  open on the order after that (4.19).
- **How:** the buyer offers a price for a quantity (at least half the listed price, below it); the farmer accepts,
  offers another price or declines. Each new price must lie **between the two last prices** (nobody goes backwards),
  each side makes **at most 3 offers**, and an offer with no answer for **48 hours** ends by itself (checked whenever
  offers are read). All rules are plain Python in `app/offer_rules.py`, with a status table like the order table.
- **Accept = order:** the offer is marked agreed with a database update that only succeeds if nobody else answered
  first, the stock is reserved, and an order is made already accepted at the agreed price; it remembers the offer code
  and the listed price ("Price agreed by bargaining (OF1007). Listed price was Rs 60 per kg"). If any step fails, the
  agreement is undone. **No money moves.**
- **Reference price:** the offer form shows today's Kalimati prices for the crop, labelled Kathmandu wholesale and not
  the farm-gate price.
- Tested: `test_offer_rules.py`, smoke test (offers section), Flutter widget tests, browser at phone size (3 Dec 2026,
  twice: the second check also tried decline, withdraw, reports both ways, admin pause / dismiss / suspend and the
  Nepali screens, and found one bug that was fixed: My orders did not show the agreed order until refreshed).

### 4.18 Reports about people and listings (Proposed, 3 Dec 2026)
- A farmer or buyer can report a person they had an order or offer with, or a listing (`app/complaint_rules.py`: the
  reasons depend on who is reported; "Other" needs a note; one open report per person and target).
- The admin's Complaints screen shows the reporter, how many open reports are about the same person, and the person's
  account; actions: dismiss, **warn** (the person sees the admin's reason in Updates and never who reported), suspend
  the account, or pause the listing. Every action needs a reason and goes to the **activity log** (`complaint_warned`, …).
- Tested: `test_rating_complaint_rules.py`, smoke test (warn, pause, dismiss, suspend), Flutter widget tests, browser
  at phone size (report → warning → seen by the farmer, 3 Dec 2026).

### 4.19 Messages on an order (Proposed, 3 Dec 2026)
- **Why:** many farmers find typing hard, so the **Call** button stays (it opens the phone's own dialer), and messages
  are added next to it. Everything stays **inside the app**: no WhatsApp or Viber buttons (the student's decision).
- **Ready-made messages** ("The produce is ready", "Please call me", "Where shall we meet?" ...) are sent with one tap.
  Only a key such as `call_me` is saved, so a Nepali farmer and an English-speaking shop owner each read it in their
  own language. People who can type may send a short message (200 characters).
- **When:** once the farmer accepts the order (the same moment the phone numbers show) until the delivery is confirmed;
  afterwards read-only. The newest message from the other side appears in Updates.
- **Privacy:** the admin can read an order's messages **only when someone reported a problem about that order**, read-
  only, and every reading is written to the activity log (`order_messages_read`).
- **Space:** at most 100 messages per order, and MongoDB deletes each message after 180 days (a TTL index). On 3 Dec
  2026 the database used about 18 MB of 512 MB, most of it Kalimati price history, so nothing needed freeing.
- **Not built, on purpose:** voice messages (the microphone needs HTTPS; much more space). Calls inside the app were
  added the next day (4.21).
- Tested: `tests/test_messages.py`, smoke test (messages section), Flutter widget tests, browser at phone size with
  three roles and Nepali (3 Dec 2026, night).

### 4.20 Tap an update to open it; phone notifications (Proposed, 4 Dec 2026)
- **Tap to open:** every update from `/api/notifications` carries the id of what it is about (order, price offer,
  input request or complaint). The app turns kind + id into a page address (`lib/features/home/update_targets.dart`):
  an order update opens that order, a message opens the order with its messages, an offer opens that offer, and so on.
  A warning has no page of its own, so it stays in the list.
- **Phone notifications are not push.** After the person presses "Turn on" in Updates, the app itself asks the server
  every minute while it is running and shows anything new in the phone's notification area (`lib/notify/`). Android
  and iPhone use the `flutter_local_notifications` package; the web uses the browser's notifications with a tiny service
  worker (`web/notify/sw.js`) and needs the https link. Tapping a notification opens the same page as tapping the
  update.
- **Honest limits:** nothing arrives while the app is closed; iOS pauses apps quickly, so on an iPhone it is in practice
  only while the app is open. Real push would need Firebase Cloud Messaging (a Firebase project, server keys and
  backend changes), which was not built.
- Tested: 3 Flutter screen tests (pretend backend and pretend notifications); browser at phone size (tap to open, and
  opening the app the way a tapped notification does). Not yet seen as a real notification on a phone.

### 4.21 Calls inside the app (Proposed, 4 Dec 2026)
- **Why:** many farmers find typing hard, and the student wants them to stay inside Krishak Sathi (no WhatsApp or Viber).
  "Call in the app" sits next to Messages on an accepted or delivered order; the phone's own Call button stays,
  because it works without internet.
- **How (WebRTC):** the voice goes **straight between the two phones or browsers** (package `flutter_webrtc`). To find
  each other they swap two short "connection descriptions" (SDP: the caller's *offer* and the *answer*), which hold
  their network addresses. The server only passes these on (`/api/orders/{id}/calls`, `/api/calls/...`) and keeps a
  small record: who called whom, which order, when, and how it ended. No outside helper servers are set up, so the
  phones use their own network addresses (works on the same Wi-Fi). A STUN server (tells each phone its outside address)
  and a TURN relay can be added in `.env` (`CALL_STUN_URLS`, `CALL_TURN_URL` ...).
- **Ringing without push:** the other app asks `/api/calls/incoming` every 4 seconds while it is open. A ring lasts 40
  seconds, then it is a missed call, shown in Updates with "Call back in the app". During a call both apps check in
  every 2 seconds; if one goes silent for 20 seconds (phone off, no internet) the call ends. One call at a time per
  person ("busy"); 30 minutes at most.
- **Privacy:** nothing is recorded; the descriptions are blanked when the call ends; the records are deleted after 180
  days (TTL index); the admin cannot call or listen.
- **Honest limits:** no push (the other app must be open); with no helper servers calls connect only when both are on
  the same Wi-Fi; across networks a STUN server helps, and mobile data usually needs a TURN relay (a cost decision);
  a browser allows the microphone only on https or on the computer itself.
- Tested: `tests/test_calls.py` (9), smoke test (10 call checks), 3 Flutter screen tests with a pretend microphone, and a
  **two-browser test** on the Mac with Chrome's pretend microphone: connected, voice packets flowing both ways, mute,
  end, missed call and call back, decline (4 Dec 2026). That test found a real bug (the server cut the description's
  last line break, which Chrome refuses), now fixed.
- **First phone test (4 Dec 2026):** connected, but one voice did not come through; a repeat in two browsers with a
  generated voice carried sound both ways, so the cause is on the phone side (not known yet). The app now starts the
  sound on purpose (a "Tap here to hear" button if the browser refuses). **Minimize** (the arrow, or **swipe down**)
  folds the call into a bar so the app can be used during a call. **Loudspeaker:** the phone app switches to the
  phone's loudspeaker; a web page cannot choose the loudspeaker, so in a browser the voice is sent to an output named
  "speaker" if the browser lists one, otherwise played about 3 times louder through the browser's sound engine
  (`call_sound_web.dart`). A sound meter tried that afternoon was removed again at the student's request. The circle
  and the word under each call button are one button (tapping "End" works). Checked in two browsers on the evening of
  4 Dec 2026. **Not yet heard working on two real phones.**


### 4.22 Profile pictures (Proposed, 4 Dec 2026)
- **What:** on Profile, each person picks one of **4 ready-made pictures** (farmer with a hat, vegetable basket, leaf,
  tractor) or **uploads a photo** (gallery, or the camera only when tapped), and can change or remove it any time. With
  no picture the first letters of the name show, as before.
- **Ready-made pictures** are original drawings made in code (`lib/widgets/avatar_art.dart`, like the vegetable
  pictures): no picture files, no photos of real people, nothing to licence, and no database space (only the number,
  e.g. `preset:2`, is stored on the user).
- **Saving space:** the app cuts the photo to a square and shrinks it to 400 × 400 pixels (about 20–40 KB); the server
  refuses more than 60 KB and keeps **one** photo per person (`profile_photos`, a new one replaces the old).
- **Privacy:** others see a picture only where the name already shows: a farmer with a listing open to buyers, and the
  other side of an order or price offer; admins see all. For anyone else the server says "no picture".
  Code: `app/avatar_rules.py`, `app/routers/avatars.py`, `lib/widgets/avatar.dart`,
  `lib/features/profile/profile_picture.dart`.
- Tested: 9 backend unit tests, 10 smoke-test checks, 5 Flutter screen tests, and by hand in a browser at phone size
  (choose, remove, Nepali, the buyer saw the farmer's photo on the listing and order cards). **Not yet:** choosing a
  real photo from a phone's gallery or camera.

### 4.23 Several shops per buyer (Proposed, 4 Dec 2026)
- **What:** a shop owner may buy for more than one shop or stall. **My shops** (its own page: Home card, Profile,
  Near me, map): add, edit, remove (asks
  first), and **Make main shop**; up to 10, Ilam and Jhapa only. Before, the database allowed one shop per buyer (a
  unique index); that rule is removed when the server starts.
- **Main shop:** Near me, Road distance and the map start from it; Near me can also "Search around this shop" for any
  other shop with a location; the map shows the other shops as "My other shop". Removing the main shop makes the
  oldest other shop main. Shops saved before this change have no mark, so the oldest counts as main
  (`app/shop_rules.py`, plain Python; `app/routers/shops.py`). `GET/PUT /api/me/shop` still work and mean the main shop.
- **Privacy unchanged:** farmers see each shop about 1 km from its place, never the phone number. Orders are not tied
  to a shop, so removing one changes no order.
- Tested: `tests/test_shops.py` (8), 10 smoke-test checks, 2 Flutter screen tests, and in a browser with a throwaway
  buyer (add two, make main, Near me around each, map, remove the main one; 4 Dec 2026, evening).

### 4.24 Simpler navigation (4 Dec 2026, navigation only)
- **Why:** the student found some screens hard to reach, mostly as shop owner and admin.
- **Shop owner tabs:** Home, Buy, Orders, Profile (4; the "Pay" tab is gone because it repeated the payments on each
  order and sounded like online payment; **Payment history** opens from Orders). Home: **Near my shop** (opens Buy on
  Near me), Price offers, crop guide, input shops; a tappable **My shops** card; harvest previews open Buy (**See all**).
- **Admin tabs:** Home, **To do** (orders needing attention, complaints, crop reports, input requests), Users, Prices,
  More (3 groups). See 4.14.
- **How:** `lib/navigation/screens.dart` (tabs and screens per role), `KsTabbedScreen` in `lib/widgets/common.dart`
  (one title bar, lists as tabs; each list keeps its own page), Home tiles pass `?show=` to open the right list.
  Updates stays under the bell because notifications open `/home/...` pages.
- Tested: 96 Flutter screen tests (2 new) and a browser check at phone size with throwaway accounts (4 Dec 2026,
  night). Not on a real phone; the new Nepali labels are a draft.

---

## 5. Data sources and resources (with where they came from)

| What | Source | Licence / terms | Used for | Date |
|---|---|---|---|---|
| Wholesale prices | Kalimati Fruits and Vegetable Market Development Board, public price pages: https://kalimatimarket.gov.np | public website; no API; permission email still to send | price dashboard, history | 26 Nov 2025 – 25 Nov 2026 |
| Crop practices (planting time, spacing, seed, fertilizer) | **Koshi Province Agriculture Diary 2083** (प्रदेश कृषि डायरी २०८३), Agriculture Development Directorate, Biratnagar, https://doad.koshi.gov.np/book (PDF kept in `5_data_and_sources/sources/`) | government publication | crop guide, calculator, zone limits (p. 101) | downloaded 25 Nov 2026 |
| Tomato diseases, pests, medicines, storage | Same Krishi Diary, printed pages 154, 179, 221–224, 251–252 (`5_data_and_sources/tomato/`) | government publication | tomato disease guide (Proposed, data only) | 2 Dec 2026 |
| Legal pesticides in Nepal | Plant Quarantine and Pesticide Management Centre, *registered pesticides and import data 2081* and banned-pesticides poster, https://npponepal.gov.np | government publication | checking every medicine in the tomato guide | 2 Dec 2026 |
| Tomato field photos for the scan | Mendeley Data, CC BY 4.0: Malik et al. 2026 (doi 10.17632/3mbnb82mxd.2), Sheikh et al. 2026 (doi 10.17632/9jxvtgh325.1), Oni & Prama 2024 (doi 10.17632/rnbsw72zb5.1), Rachin & Likhon 2025 (doi 10.17632/jttrv2w27r.2), Hossain et al. 2025 (doi 10.17632/93h9p62kg4.1) | CC BY 4.0 | tomato-only scan model (installed 3 Dec 2026) | 2–3 Dec 2026 |
| District borders of Ilam and Jhapa | OpenStreetMap relations 4589476 (Ilam) and 7522458 (Jhapa), via Nominatim | © OpenStreetMap contributors, ODbL 1.0 | pilot-area check, border on maps | 25 Nov 2026 |
| Street map tiles, place search | OpenStreetMap tiles and Nominatim | ODbL; light use only (usage policy) | maps, search | live |
| Satellite photos | Esri World Imagery and Esri Clarity (credit: Esri, Maxar, Earthstar Geographics) | free use with credit; a public launch should use an Esri key | satellite view | live |
| Farm height | Open-Meteo Elevation API, https://open-meteo.com | free, no key | zone of a farm | live |
| Road distance | OSRM public demo server, https://router.project-osrm.org | demo server, light use | buyer's road distance | live |
| Input shops | eSewa merchant list, Koshi Province (PDF, Feb 2026), https://blog.esewa.com.np/storage/uploads/HZlU8Ls9rE2ZCdOfOFdYOkTvnnWqJ9rzJBFsTTBM.pdf; OpenStreetMap (1 shop) | public list | input-shop directory (41 shops) | 26 Nov 2026 |
| Agriculture offices | Agriculture Knowledge Centre Ilam (https://www.ilam.akc.gov.np) and Jhapa (https://jhapa.akc.gov.np) | government websites | contacts for confirming shops | 26 Nov 2026 |
| Leaf photos for the scan model | PlantVillage; Mendeley Data sets for cabbage/cauliflower, brinjal, chilli, maize, tea, coffee; iBean (all listed with authors and DOIs in `4_leaf_scan_model/README.md`) | mostly CC BY 4.0; iBean MIT | training the scan model | Nov 2026 |
| Photos for the crop check experiment | Mendeley Data leaf sets for potato, cauliflower, radish, pea, cucumber, maize, beans, pumpkin, brinjal (CC BY 4.0); iBean (Hugging Face, MIT); iNaturalist observations (photo licences CC0, CC BY, CC BY-SA only; photographer of every photo in `5_data_and_sources/crop_check/inaturalist/credits.csv`); BioCLIP model (imageomics, MIT) | as listed | crop check experiment (Proposed, not in the app) | 3 Dec 2026 |
| Nepali font | Noto Sans Devanagari (Google Noto project) | SIL Open Font License | Nepali text on the web | 24 Nov 2026 |

Software libraries (all free and open source): FastAPI (MIT), Uvicorn, Pydantic, PyMongo (Apache-2.0), Flutter (BSD-3), flutter_map (BSD-3), PyTorch (BSD-3), ONNX Runtime (MIT), PyJWT, pytest.

---

## 6. Testing (evidence), 27 Nov 2026, updated 4 Dec 2026

| Test | How to run | Result |
|---|---|---|
| Server unit tests | `cd 1_backend_server && .venv/bin/python -m pytest -q` | **444 passed** (4 Dec 2026, evening) |
| App tests | `cd 2_mobile_app_flutter && flutter analyze && flutter test` | no issues, **102 passed** (4 Dec 2026, late night; includes every screen of every role at 320, 768 and 1280 px wide, English and Nepali) |
| End-to-end smoke test (real server + Atlas) | `cd 1_backend_server && .venv/bin/python -m app.scripts.smoke_test` | **308 passed, 0 failed** (4 Dec 2026, evening; including the bargaining, buyer-rating, 5-photo, report, messages, call, profile-picture and several-shops checks) |
| Security probe (one-off, throwaway accounts) | tokens, roles, messages, calls, suspended accounts, login lock, secret files, CORS | **50 checked, 0 failed** (4 Dec 2026, late night; details in the status checklist) |
| By hand | browser at phone size (every farmer and buyer screen, 27 Nov 2026; bargaining, ratings both ways and a report with throwaway accounts, 3 Dec 2026); the student's phone over the https link (My location, My farms, 26 Nov 2026) | worked; details in `6_documents/STATUS_AND_TEST_CHECKLIST.md` |

Unit tests use a fake database and the app tests a pretend backend; the smoke test and the browser checks use the real server.

---

## 7. What is Baseline, what is Proposed, what is Pending

- **Baseline (approved synopsis):** accounts for farmer, buyer/shop owner and admin; harvest listings; Kalimati price
  dashboard; map and distance (OpenStreetMap, OSRM; the Baseline list also names Folium, the map of the Streamlit app);
  admin for users, prices and reports. The Baseline list names Streamlit for the app; the supervisor approved Flutter
  instead on 2 Dec 2026 (check the synopsis wording).
- **Proposed (built, waiting for approval):** order steps and payment records, ratings (both ways since 3 Dec 2026),
  bargaining with price offers, reports about people and listings, messages on an order, calls inside the app, profile pictures, several shops per buyer, security extras, photos (up to 5), updates,
  crop guide/calculator/input shops/reports by zone, tomato diseases and pests from the book, input requests, leaf scan,
  the Flutter app (approved 2 Dec 2026), maps with
  satellite and My location, Ilam/Jhapa-only, several farms, Nepali text. The full list with tick boxes:
  `6_documents/SUPERVISOR_APPROVAL_LIST.md`.
- **Pending / not ready (say so if asked):** SMS, online payment (on
  purpose), a public server with real HTTPS, a signed release app for Play Store/App Store, iPhone build, publishing the
  39 book rows and the 8 tomato disease rows (after the check), retraining the scan on tomato field photos, phone numbers of the 41 shops, Nepali review, a scan of real field leaves.

---

## 8. Demo plan for the defence (about 10 minutes)

Before the defence: `bash start_krishak.sh` (builds the app and starts it on http://localhost:8000) or `bash phone_test.sh start` (phone app). Check the
database answers: open `http://localhost:8000/health/db`. If the Wi-Fi changed, add the new public IP in MongoDB Atlas →
Network Access (`cd 1_backend_server && .venv/bin/python -m app.scripts.check_db` shows it).

1. **Folders** (1 min): show this file's folder map; open `1_backend_server/app/order_rules.py` to show "rules in one table".
2. **Farmer** (3 min): log in (code from `bash phone_test.sh codes`), Home with prices and map, add a harvest with a photo,
   My farms with satellite map and My location, Guide (zone banner, calculator, tomato → Diseases and pests), input shops.
3. **Buyer** (2 min): browse (photo date, farmer stars), map with Ilam/Jhapa buttons, order a harvest; farmer accepts;
   handover code; delivery; record payment; rating. Or bargain: "Make an offer" (Kalimati reference shown), the farmer
   offers another price, the buyer accepts, and the order appears at the agreed price.
4. **Prices** (1 min): dashboard, history chart, "reference prices, not farm-gate".
5. **Admin** (1 min): users, book table and Diseases (book) tab with the "check and publish" rule, input-shop directory, activity log.
6. **Proof** (1 min): run the tests or show the latest results (section 6).

## 9. Questions the panel may ask (short answers)

- **Does the server hear the calls? Why not WhatsApp?** No: the voice goes straight between the two phones (WebRTC) and
  nothing is recorded; the server only passes on how to connect and deletes that when the call ends. WhatsApp would
  send farmers out of the app, which the student decided against. Limits: the other app must be open, and with no
  helper servers set up, calls connect only on the same Wi-Fi.
- **Why no online payment?** Out of scope on purpose; handling money needs licences and security reviews. The app keeps
  records, and the receiver verifies them.
- **How are prices collected without an API?** By reading Kalimati's public page slowly (20 s apart); the data is
  labelled as Kathmandu wholesale reference prices. Written permission is still to be requested.
- **Where do the fertilizer numbers come from?** Only from the Koshi Province Agriculture Diary 2083, with page numbers;
  an admin checks each row before farmers see it. The app never invents numbers.
- **How is a farmer's privacy protected?** Places shown to others are rounded to ~1 km; buyer shop phones are never shown
  to other users; passwords are hashed; codes and tokens are stored only as hashes.
- **How accurate is the leaf scan?** Since 9 Dec 2026 (DINOv2 model): about 51 % right on a photo set from a place it
  never saw (8 places), 47 % on 85 new web photos, and about 90 % when it says "fairly sure" (healthy or leaf curl
  only). Before that: 0.965 on lab-style photos, but on field photos the first model was weak. The
  3 Dec tomato-only model trained on field photos got 43 % right on a photo set from a place it never saw (tested on five
  places; the first tomato model 36 %, the all-crops model 20–24 %), now also names leaf miner, and says "cannot tell" instead of guessing for about half. So it gives hints, never a diagnosis; real
  accuracy in Ilam needs local photos labelled by an agriculture officer.
- **Why only Ilam and Jhapa?** The pilot area of the project; the real district borders are checked by the server.
- **How do you know it works?** 389 + 65 automated tests, a 262-check end-to-end test against the real database,
  and hand checks in the browser and on a phone (section 6).
- **Why offers and not chat for bargaining?** Offers keep every price on record, follow the same rules for everyone
  (no going backwards, 3 offers each, 48 hours), and can be checked by the admin. Free chat would need moderation and
  would show phone numbers before anyone agreed. Once a price is agreed, both see each other's phone and can call.
- **Why Flutter instead of Streamlit?** One code base gives an Android app, an iPhone app and a web page, and it can
  use the phone's camera, GPS and secure storage. Streamlit is a web page only. The Flutter app got every screen on
  24 Nov 2026; the supervisor approved it on 2 Dec 2026 and the Streamlit app was removed. The server did not change.
- **Why are some medicine doses hidden?** A dose is shown only when the product strength matches Nepal's registered
  list; the book's Bt strength does not, so it is held back for the admin until the plant protection office confirms.
