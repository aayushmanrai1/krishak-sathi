# Krishak Sathi — Backend (FastAPI + MongoDB)

Status of each part: see `../6_documents/STATUS_AND_TEST_CHECKLIST.md` (the table that used to be here was from the first week and is out of date).
Every endpoint and who may call it: `../6_documents/API.md`. How the backend is laid out, its database collections and security design: `../6_documents/ARCHITECTURE.md`.

## 1. One-time setup (Mac)

Open the `Krishak sathi` folder in VS Code, then **Terminal → New Terminal**. Run these one at a time:

```bash
cd 1_backend_server
python3 --version          # needs 3.10 or newer
python3 -m venv .venv      # creates a private box for this project's libraries
source .venv/bin/activate  # your prompt should now start with (.venv)
pip install -r requirements.txt
```

Next time you open a terminal, run `cd 1_backend_server` and `source .venv/bin/activate` again.

## 2. Run the tests (no database needed)

```bash
python -m pytest
```
On 24 Nov 2026: `225 passed`.

## 3. Create the free MongoDB Atlas database

1. Go to mongodb.com/atlas, sign up, and create a **free (M0)** cluster.
2. **Database Access** → add a database user (username + password). Save the password.
3. **Network Access** → add your current IP address (needed to connect from your Mac).
4. **Connect → Drivers** → copy the connection string (starts with `mongodb+srv://`).
5. In VS Code, copy `1_backend_server/.env.example` to `1_backend_server/.env`, then put your connection string in `MONGODB_URI` (replace `<password>`). Set `ADMIN_API_KEY` to a long random text.
6. **Never** share `.env`, paste it in chat, or commit it. `.gitignore` already blocks it.

## 4. Start the server

```bash
uvicorn app.main:app --reload
```
Open these in your browser:
- http://127.0.0.1:8000/health → should show `"status": "ok"`
- http://127.0.0.1:8000/health/db → should show `"database": "reachable"` (if not, check the password and your IP in Atlas)
- http://127.0.0.1:8000/docs → interactive page to try every endpoint

Stop the server with `Ctrl + C`.

## 5. Put in a price by hand (fallback path)

On http://127.0.0.1:8000/docs open `POST /api/admin/prices` → **Try it out**. Use the key you set in `.env` in the `x-admin-key` box and this body (this is a **TEST value**, not a real price):

```json
{
  "item_name_ne": "गोलभेडा ठूलो(नेपाली)",
  "unit": "kg",
  "price_min": 60,
  "price_max": 70,
  "price_avg": 65,
  "price_date_bs": "2083-08-03",
  "source_note": "test entry"
}
```
Then open `GET /api/prices/latest` — you should see it, with `"crop_group": "tomato"`.

## 6. Kalimati prices (checked 25 Nov 2026)

Kalimati has **no API** (Kalimati told the student this in Nov 2026). The app reads the public website slowly:
- The daily price list on https://kalimatimarket.gov.np is in the page itself, and `app/kalimati/parsing.py` reads it (about 100 items, checked 25 Nov 2026).
- The price-history page warns that many quick requests from one internet address can get it blocked. So the scripts wait between requests and stop at once if the site refuses.

## 7. Today's prices: the collector

```bash
.venv/bin/python -m app.kalimati.collector --dry-run   # read and show, save nothing
.venv/bin/python -m app.kalimati.collector             # read and save today's list
```
- If the page can't be read it prints `NO CHANGES MADE` and your old prices stay.
- **Automatic:** `start_krishak.sh` and `phone_test.sh` start the backend with `PRICE_COLLECT_EVERY_HOURS=6`, so it reads today's list about 20 seconds after start-up and then every 6 hours (one request each time). Leave the setting at 0 (default) to switch it off.
- If you see `CERTIFICATE_VERIFY_FAILED`, run the "Install Certificates.command" file in your Python folder (python.org installs). Do **not** turn off certificate checking.

### Past prices (history)

```bash
.venv/bin/python -m app.kalimati.backfill --days 90     # last 3 months, about 40 minutes
.venv/bin/python -m app.kalimati.backfill --days 365    # last year, about 3 hours
```
One full price list per day, newest first, at least 20 seconds apart. You can stop it with Ctrl + C and run it again; finished days are skipped (`../5_data_and_sources/kalimati/fetch_log.csv`). Every price is also written to `../5_data_and_sources/kalimati/kalimati_prices.csv` for your report. Saved with `source = kalimati_history`.

## What each file does

This is the first-week list. The full, current layout is in `../6_documents/ARCHITECTURE.md`.

```
1_backend_server/
  app/
    main.py            starts the API, health checks
    config.py          reads settings from .env
    database.py        MongoDB connection and indexes
    schemas.py         shapes of API requests/responses (with validation)
    prices_store.py    saves one price (insert or update)
    routers/prices.py  the price endpoints
    kalimati/
      parsing.py       reads the Kalimati page (tested)
      collector.py     downloads + saves daily prices
      backfill.py      downloads past days, slowly (history)
  tests/test_parsing.py
  requirements.txt  .env.example  pytest.ini
```

## Known limits / open decisions

- Prices are **Kalimati wholesale reference prices**, not farm-gate prices in Ilam/Jhapa. The API says so in every response.
- Dates are stored as Nepali (BS) dates, exactly as Kalimati publishes them. No BS→AD conversion yet.
- "Green beans" = Kalimati's घिउ सिमी (लोकल) and घिउ सिमी (हाइब्रीड) (decided 25 Nov 2026, `crop_group_for` in `app/kalimati/parsing.py`).
- `ADMIN_API_KEY` is a temporary guard, not real security.

## 13. Road distance (OSRM)  — PROPOSED, tested: unit tests, and the live call on 24 Nov 2026 (smoke test `route source: osrm`, and in the browser)

`GET /api/nearby/route?listing_id=...&latitude=...&longitude=...` (buyers can omit the coordinates to use their saved shop)
returns the straight-line distance and, when OSRM answers, the road distance and driving minutes (`source: "osrm"`).
If OSRM cannot be reached it returns only the straight-line distance (`source: "straight_line"`), so the page never breaks.
It uses the same ~1 km privacy-rounded listing location as the search.

* By default the free public demo server `https://router.project-osrm.org` is used. It is meant for light use only.
  For real use run your own OSRM server and put `OSRM_URL=http://...` in `1_backend_server/.env` (a value set in the terminal wins over the file).
* Code: `app/routing.py` (URL building, answer parsing, safe call), `tests/test_routing.py` (6 tests with mocked answers).
* `python -m app.scripts.smoke_test` now also checks shop profile, nearby search, privacy rounding and the route endpoint.

## 14. Extras from the UI design — PROPOSED, written, NOT yet run against the live server

New endpoints (code: `app/routers/extras.py`, `app/extras_schemas.py`, `app/extras_indexes.py`, tests: `tests/test_extras_schemas.py`):
* Crop problem reports (text only, **no AI, no photos**): farmers send, admin marks reviewed / needs details / referred (logged).
* Crop guidance: written by the admin **from verified sources only**; the app ships with NO agronomy numbers. Farmers see only published guides.
* Input-shop directory (admin-entered): farmers search; availability and prices must be confirmed with the shop. No ordering.
* `GET /api/nearby/shops`: farmers see registered buyer shops nearby (positions rounded to ~1 km, no phone numbers).
* `POST /api/admin/market-prices`: admin enters a Kalimati price by hand when the reader fails.

Deliberately NOT built (outside the approved synopsis or undecided): AI crop scan, photo upload, input-request ordering.
`python -m app.scripts.smoke_test` now also checks these endpoints and cleans up after itself (a real green-beans guide is backed up and restored).

## 15. Security: email codes, forgot password, login with password (2-step login optional, off by default), remember me, change number, handover code — PROPOSED, NOT yet run against the live server
What it does:
- **Sign-up** verifies the EMAIL address with a 6-digit code (`/api/auth/otp/request` → `/api/auth/otp/verify` → proof token → `/api/auth/register`). The phone number is saved but not verified (no SMS is used).
- **Forgot password**: enter phone or email; the code goes to the email on the account (to the phone only if the account has no email). The answer is the same whether or not the account exists.
- **Login needs only the right password** (since 3 Dec 2026, asked by the student: a code at every login annoyed users). The email was already proven at sign-up. With `LOGIN_EMAIL_CODE=true` in `.env` the old 2-step login comes back: password, then a 6-digit code emailed to the account address. Even then it is not asked when "keep me logged in" logs the browser in again, nor for accounts without an email (old accounts, admin accounts made by `create_admin`). A phone number cannot be proven genuine without SMS.
- **Change phone number** (logged in): code to the account email + current password.
- **Remember me**: 30-day token, stored only as a hash, replaced every time it is used, cancelled by logout, password reset or number change.
- **Handover code** (buyer ↔ farmer): when an order is accepted the buyer sees a 6-digit code. The farmer must type it to record the delivery. Only the buyer can read it.
- Codes: only a hash is stored; valid 10 minutes; 5 wrong tries cancel the code; 60 seconds between codes; 5 codes per hour per address; a proof works once.
- Browsers are told not to cache `/api/` answers; login is limited to 5 wrong passwords per 15 minutes.

### Real emails with a free Gmail account (step by step)
1. Use a Gmail account for the project (a new one such as krishaksathi.project@gmail.com is better than your personal one).
2. Google account → Security → turn ON **2-Step Verification** (Google's own, with your phone).
3. Google account → Security → search "App passwords" → create one named `krishak` → Google shows 16 letters. Copy them (no spaces).
4. In the backend folder run `.venv/bin/python -m app.scripts.set_email --dialog` (small Mac windows; leave out `--dialog`
   for questions in the Terminal). Set up and tested this way on 2 Dec 2026. It asks for the Gmail address, the app password
   (typing is hidden) and where to send a test email. It sends the test email the same way the app does and only then saves
   these lines in `1_backend_server/.env` (never share them):
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yourname@gmail.com
SMTP_PASSWORD=the16letterapppassword
SMTP_FROM=yourname@gmail.com
```
5. Restart (`bash stop_krishak.sh && bash start_krishak.sh`). Codes now go to real inboxes (check Spam too), and
   `logs/backend.log` shows "Email code sent to r***@gmail.com [login]" (never the code).
Without these lines (default) the code is written to `logs/backend.log` and nothing is emailed.

What the email looks like (2 Dec 2026, `app/notify.py`): sender "Krishak Sathi" (change with `SMTP_FROM_NAME`), subject
"Krishak Sathi code / कृषक साथी कोड" (the code is not in the subject), the code in English and Nepali (Nepali is a first draft),
valid 10 minutes, "never share it". The mail server's certificate is always checked; port 587 uses STARTTLS, port 465 TLS.
If sending fails, the log says why (for example "refused the login (check SMTP_USER and the app password)") and the failed
code does not count towards the 60-second wait or the hourly limit. A normal Gmail account sends about 500 emails a day.

Codes for PHONE numbers: `OTP_DELIVERY=console` (log only) by default. `sparrow` / `aakash` SMS adapters exist but are untried and need a paid account.

Not in this version: HTTPS (needed before real use; passwords travel as plain HTTP on localhost only), device list, accounts created before this update have no verified email (they log in with the password only until an email is added; not built).


## 16. Leaf scan (PROPOSED, model not trained yet)
- `GET /api/scan/status`, `POST /api/scan` (farmer only). Needs `1_backend_server/models/crop_scan.onnx` + `crop_scan_labels.json` (made by `4_leaf_scan_model/train_crop_scan.py`) and `pip install onnxruntime numpy pillow`. Without them: status says not ready, scan answers 503.
- Safety: the photo is processed in memory and never stored; JPEG only, max 250 KB, image size checked before decoding; max 20 scans per hour per farmer; the model file must match its SHA-256 in the labels file; results are hints with a confidence level, never a diagnosis.
- Camera: the app opens the camera only after the farmer taps "Allow camera" (the browser then asks too). Gallery photos need no camera permission. Camera needs https or localhost.
