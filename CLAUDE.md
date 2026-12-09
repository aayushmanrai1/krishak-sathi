# Krishak Sathi: notes for Claude

Final-year BIT (Hons.) project, Lincoln University College. A farmer support and direct market platform for small vegetable farmers in Nepal (pilot area: Ilam and Jhapa). The student is the only developer and is still learning, so explain steps in plain English, one command at a time, and say what each step does.

## Status labels (always use them)

Every feature, in code comments, READMEs and replies, carries one of these labels:

- **Baseline**: in the approved synopsis.
- **Proposed**: added later. Needs supervisor approval before it counts as part of the project.
- **Implemented**: code written.
- **Tested**: checked by actually running it. Say where and how (unit tests, smoke test, by hand in a browser, on which date).
- **Pending**: not built.

Never call something tested unless it was run. "Tests pass with a stand-in" is not the same as "checked in a real browser". The supervisor list in `6_documents/SUPERVISOR_APPROVAL_LIST.md` depends on these labels being honest.

## Scope rules

- Only Ilam and Jhapa (pilot area, 25 Nov 2026): the backend refuses other districts and places outside their borders (`5_data_and_sources/geo/ilam_jhapa_districts.geojson`, `listing_rules.district_at`). Keep maps, search and forms to these two districts.
- The approved crops are tomato, potato, cauliflower, cabbage and green beans. Anything beyond them (extra scan crops, tea, coffee) is Proposed.
- Email codes really go to users' inboxes (Gmail set up 2 Dec 2026 with `app.scripts.set_email --dialog`; tested with a forgot-password code). Do not print or log codes.
- Payments are records only. No money moves through the app. Do not add payment processing.
- Prices are Kalimati wholesale reference prices, not farm-gate prices. Every price answer says so.
- Crop guidance and the input calculator ship with no agronomy numbers of our own. Numbers come only from a verified book with page numbers (now `5_data_and_sources/guidance/koshi_krishi_diary_2083_vegetables.csv`, from the Koshi Province Agriculture Diary 2083), loaded as drafts; an admin checks each row against the book and publishes it. Never invent dosages, prices or yields, and never fill an empty cell.
- The leaf scan gives hints with a confidence level, never a diagnosis.
- Not built, do not present as working: SMS delivery, HTTPS, a release-ready Android/iOS app, online payment. Input requests to shops exist (Proposed, 25 Nov 2026) but only as requests the admin passes on by phone.
- Kalimati has no API. Read its public pages slowly: the history script waits at least 20 seconds between requests because the site warns it may block fast callers.

## Secrets

- `1_backend_server/.env` holds the MongoDB password, `JWT_SECRET` and the Gmail app password. Never read it aloud, print it, paste it in chat or commit it. Edit `1_backend_server/.env.example` for new settings instead.
- Do not turn off certificate checking to fix `CERTIFICATE_VERIFY_FAILED`. Use the Python "Install Certificates.command".

## Layout

```
1_backend_server/      FastAPI + MongoDB Atlas API (Python). Start: 1_backend_server/README.md
2_mobile_app_flutter/  Flutter app (Android, iOS, web): the ONLY app (supervisor approved Flutter, 2 Dec 2026)
                       screen text: tool/texts/i18n*.py (English + Nepali) -> lib/i18n/texts.g.dart
4_leaf_scan_model/     leaf-scan model training (Colab notebook and scripts)
5_data_and_sources/    kalimati/ prices CSV · guidance/ Koshi diary rows + checking page · sources/ the book PDF
                       geo/ Ilam and Jhapa borders · input_shops/ shop lists
6_documents/           status checklist, supervisor list, architecture, API
logs/                  backend.log from start_krishak.sh; web.log from phone_test.sh
DEFENCE_GUIDE.md       mid-term defence guide (folder map, mechanisms, sources); keep it up to date
```
Folders were renamed on 27 Nov 2026 (backend → 1_backend_server, flutter_app → 2_mobile_app_flutter, frontend →
3_web_app_streamlit, ml → 4_leaf_scan_model, data → 5_data_and_sources, docs → 6_documents).
The Streamlit app (3_web_app_streamlit) was removed on 2 Dec 2026 after the supervisor approved Flutter as the only app
(the folder was moved to the Mac's Trash as 3_web_app_streamlit_removed_2026-12-02). The folder number 3 is left unused.

More detail: `6_documents/ARCHITECTURE.md` and `6_documents/API.md`.

## Commands

All Python runs from the one virtual environment in `1_backend_server/.venv`.

```bash
bash start_krishak.sh                      # builds the Flutter web app if it changed, then ONE server on :8000 (API + app)
bash stop_krishak.sh
bash phone_test.sh start|codes|stop          # Flutter web app for phones on the same Wi-Fi; prints an https link (needed for My location) and an http link

cd 1_backend_server && .venv/bin/python -m pytest -q                 # backend unit tests, no database needed
cd 1_backend_server && .venv/bin/python -m app.scripts.smoke_test    # end-to-end checks, server must be running
cd 1_backend_server && .venv/bin/python -m app.scripts.check_db      # why the Atlas connection fails
cd 1_backend_server && .venv/bin/python -m app.kalimati.backfill --days 90   # past Kalimati prices, slowly (resumable)
cd 1_backend_server && .venv/bin/python -m app.scripts.load_guidance        # book rows -> unpublished drafts (new rows only)
cd 2_mobile_app_flutter && flutter analyze && flutter test          # screen tests with a pretend backend
cd 2_mobile_app_flutter && python3 tool/export_strings.py          # after changing tool/texts/i18n*.py
cd 2_mobile_app_flutter && python3 tool/export_pilot_area.py   # after changing 5_data_and_sources/geo: copies the district borders into the app
```

The `.claude/launch.json` has two preview servers for the Flutter web app: `backend-for-flutter-web` (backend on :8001 with CORS for :5050) and `flutter-web` (:5050).

## Code conventions

- Money is stored as whole paisa and quantities as whole hundredths of a unit (`app/money.py`). Never use floats for stored money.
- Roles come from the database, not the token (`app/deps.py`, `require_roles`). Admins cannot sign up through the API; use `app.scripts.create_admin`.
- Order and payment steps follow the tables in `app/order_rules.py`. Change the table, not scattered `if` checks.
- Every admin action that touches money, deliveries or ratings is written to `admin_activity` (`app/audit.py`).
- Listing locations shown to others are rounded to about 1 km unless the farmer chose to share the exact one. Nearby shop searches never show phone numbers.
- Settings go in `app/config.py` (`Settings`) so they are read from `1_backend_server/.env`, and get a line in `1_backend_server/.env.example`. Do not read settings with `os.environ` directly.
- All screen text lives in English and Nepali in `2_mobile_app_flutter/tool/texts/i18n*.py` (copied into `lib/i18n/texts.g.dart` by `python3 tool/export_strings.py` in `2_mobile_app_flutter/`, which refuses to write when a key, placeholder or text is missing in one language; never edit the `.g.dart` file by hand), plus `2_mobile_app_flutter/lib/i18n/strings.dart` for a few Flutter-only texts. The Nepali is a first draft and needs a Nepali speaker to review it; say so when adding text.
- Business rules sit in plain-Python modules with no FastAPI imports (`*_rules.py`, `calc.py`, `geo.py`) so they are easy to test.

## When finishing work

- Run the relevant tests and report the real result, including failures.
- Update the status table in `6_documents/STATUS_AND_TEST_CHECKLIST.md`, and `6_documents/SUPERVISOR_APPROVAL_LIST.md` if a Proposed item changed.
- Demo prices must be removed before real use: `.venv/bin/python -m app.scripts.seed_demo_prices --remove`.
