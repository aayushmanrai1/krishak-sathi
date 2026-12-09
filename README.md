# Krishak Sathi

A farmer support and direct market platform for small vegetable farmers in Nepal (pilot area: Ilam and Jhapa). Farmers list their harvest, buyers and shop owners order it directly, and both see daily Kalimati wholesale reference prices.

Final-year BIT (Hons.) project, Lincoln University College.

**For the defence: start with [DEFENCE_GUIDE.md](DEFENCE_GUIDE.md)** (folder map, how every part works, all sources).

## What is in it

| Part | Folder | Built with | Status (2 Dec 2026) |
|---|---|---|---|
| Server (API) | `1_backend_server/` | FastAPI, MongoDB Atlas | Implemented. **295** unit tests pass (2 Dec 2026); end-to-end smoke test **196 passed, 0 failed** (2 Dec 2026). |
| The app | `2_mobile_app_flutter/` | Flutter (Android, iOS, web) | The only app: the supervisor approved Flutter on 2 Dec 2026, and the Streamlit app was removed the same day. All screens built; **46** tests pass (2 Dec 2026); every farmer and buyer screen checked in a browser at phone size (27 Nov 2026); My location and My farms tried on the student's phone (26 Nov 2026). No signed release build; no iPhone build yet. |
| Leaf scan model | `4_leaf_scan_model/` | PyTorch (Colab) → ONNX | Proposed. 50 classes, 11 crops, test accuracy 0.965 on lab-style photos; runs on the server. No real field leaf scanned yet. |
| Data and sources | `5_data_and_sources/` | CSV, PDF, GeoJSON | Kalimati prices (362 market days, 37,562 prices), 39 crop-guide rows from the Koshi diary (not yet published), Ilam/Jhapa borders, 41 input shops. |
| Documents | `6_documents/` | Markdown | status checklist, supervisor list, API, architecture. |

Unit tests use a fake database and the app's screen tests use a pretend backend; the smoke test and browser checks use the real server.
Which features are Baseline and which are Proposed: [6_documents/SUPERVISOR_APPROVAL_LIST.md](6_documents/SUPERVISOR_APPROVAL_LIST.md).
Full status and tests: [6_documents/STATUS_AND_TEST_CHECKLIST.md](6_documents/STATUS_AND_TEST_CHECKLIST.md).

### Main features

- Three roles: farmer, buyer (shop owner) and admin.
- Farmers add, publish, pause and close harvest listings, with up to 3 photos and an optional location.
- Buyers browse listings, search near their shop on an OpenStreetMap map, see road distance (OSRM) and place orders.
- Order steps: request, accept or reject, deliver (with a 6-digit handover code), confirm or dispute. Payments are records only; no money moves through the app.
- Farmers rate buyers. An Updates list shows what the other side did.
- Market price dashboard with Kalimati wholesale reference prices and price history.
- Guide: crop guide and calculator by farming zone from the Koshi Province Agriculture Diary 2083 (39 rows with page numbers, published after the admin's check), input-shop directory (41 shops), input requests to shops, crop problem reports with a photo, leaf scan hints.
- Maps: satellite and street map, place search, My location, Ilam and Jhapa borders, map of nearby farms/shops/harvests for each role; several farms per farmer.
- Security: emailed code at sign-up and every login, forgot password, "keep me logged in", change phone number.
- Admin: overview numbers, users (suspend and reactivate), orders needing attention, crop reports, guidance, manual price entry, activity log.
- English and Nepali text. The Nepali is a first draft and needs review by a Nepali speaker.

## Quick start (Mac)

First time only: set up the backend as described in [1_backend_server/README.md](1_backend_server/README.md) (virtual environment, MongoDB Atlas, `1_backend_server/.env`), and install Flutter (see [2_mobile_app_flutter/README.md](2_mobile_app_flutter/README.md)).

Start Krishak Sathi (it builds the Flutter web app when the app changed, about 1-2 minutes, then starts one server for the API and the app):

```bash
bash "/Users/AayushManRai/Krishak sathi/start_krishak.sh"
```

It opens http://localhost:8000 (the app). The API's try-it-out page is http://localhost:8000/docs. The log goes to `logs/backend.log`. Until Gmail is set up, login codes are written to `logs/backend.log`. For phones on the same Wi-Fi use `bash phone_test.sh start` instead.

Stop everything:

```bash
bash "/Users/AayushManRai/Krishak sathi/stop_krishak.sh"
```

Create the first admin account (admins cannot sign up in the app):

```bash
cd "/Users/AayushManRai/Krishak sathi/1_backend_server" && .venv/bin/python -m app.scripts.create_admin
```

Running the app on an Android emulator, an iPhone simulator or a phone: [2_mobile_app_flutter/README.md](2_mobile_app_flutter/README.md) and [6_documents/HOW_TO_RUN_ON_PHONES.md](6_documents/HOW_TO_RUN_ON_PHONES.md).

## Run the tests

```bash
cd "/Users/AayushManRai/Krishak sathi/1_backend_server" && .venv/bin/python -m pytest -q
```

```bash
cd "/Users/AayushManRai/Krishak sathi/2_mobile_app_flutter" && flutter analyze && flutter test
```

End-to-end smoke test (the backend must be running and connected to Atlas):

```bash
cd "/Users/AayushManRai/Krishak sathi/1_backend_server" && .venv/bin/python -m app.scripts.smoke_test
```

## Folder layout

```
Krishak sathi/
  README.md                this page
  DEFENCE_GUIDE.md         defence guide: folder map, every mechanism, sources, demo plan
  CLAUDE.md                working notes for Claude Code
  start_krishak.sh         build + start the app on :8000   stop_krishak.sh   stop it
  phone_test.sh            phone app for phones on the same Wi-Fi (https link)
  1_backend_server/        server (API), rules, database, tests      -> 1_backend_server/README.md
  2_mobile_app_flutter/    the app (Flutter: Android, iOS, web)      -> 2_mobile_app_flutter/README.md
                           (3_web_app_streamlit/ was removed on 2 Dec 2026; the number 3 is left unused)
  4_leaf_scan_model/       leaf-scan model training                  -> 4_leaf_scan_model/README.md
  5_data_and_sources/      prices, book rows, book PDF, borders, shops (each subfolder has a README with its source)
  6_documents/             project documents (below)
  logs/                    logs written while running
```

## Documents

| Document | What it covers |
|---|---|
| [6_documents/Krishak_Sathi_Defence_Guide.pdf](6_documents/Krishak_Sathi_Defence_Guide.pdf) | The defence guide as a PDF (A4, for printing or sending to the professor) |
| [6_documents/HOW_TO_RUN_ON_PHONES.md](6_documents/HOW_TO_RUN_ON_PHONES.md) | Step by step: Android Studio emulator, your phone by USB, the professor's phone (browser link or APK) |
| [DEFENCE_GUIDE.md](DEFENCE_GUIDE.md) | For the defence: folder map, how every part works, data sources and resources, test evidence, demo plan, likely questions |
| [6_documents/PRD.md](6_documents/PRD.md) | Product requirements: problem, users, features with status labels, scope, risks |
| [6_documents/ARD.md](6_documents/ARD.md) | Architecture requirements: technology choices and reasons, security, data, outside services |
| [6_documents/ARCHITECTURE.md](6_documents/ARCHITECTURE.md) | How the parts fit together, database collections, order and payment steps, security design |
| [6_documents/API.md](6_documents/API.md) | Every API endpoint and which role may call it |
| [6_documents/STATUS_AND_TEST_CHECKLIST.md](6_documents/STATUS_AND_TEST_CHECKLIST.md) | What is built, what is tested, final test steps |
| [6_documents/SUPERVISOR_APPROVAL_LIST.md](6_documents/SUPERVISOR_APPROVAL_LIST.md) | Baseline vs Proposed features, for supervisor sign-off |
| [1_backend_server/README.md](1_backend_server/README.md) | Backend setup, Atlas, Kalimati collector, email codes, road distance, scan |
| [2_mobile_app_flutter/README.md](2_mobile_app_flutter/README.md) | Flutter app: devices, backend address, tests |
| [4_leaf_scan_model/README.md](4_leaf_scan_model/README.md) | Training the leaf-scan model, datasets and their licences |

## Honest limits (for the report)

- Prices are Kalimati wholesale reference prices, not farm-gate prices in Ilam or Jhapa.
- Only Ilam and Jhapa (pilot area): other districts and places outside their borders are refused.
- The 39 crop-guide rows are not published until an admin checks them against the book; the 41 input shops have no phone numbers yet.
- Payments are records only. Online payment is not built.
- Scan training photos come from Bangladesh, Sri Lanka and lab settings, not Ilam. Real accuracy will be lower than the test number, and results are hints, not a diagnosis.
- No real HTTPS server yet. For phone tests `phone_test.sh` makes a test https link with a certificate made on the Mac (phones warn once). A public server with a real certificate is needed before real use.
- SMS codes are not sent (adapters written, no account). Real email needs a Gmail app password.
- Demo prices were removed on 25 Nov 2026; test accounts made during checks are deleted afterwards.
