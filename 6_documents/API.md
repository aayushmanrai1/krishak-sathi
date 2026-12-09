# Krishak Sathi API (23 Nov 2026, updated 3 Dec 2026)

Base address when running locally: `http://127.0.0.1:8000`. The live, clickable version of this list is at http://127.0.0.1:8000/docs while the backend runs. That page is generated from the code, so if this file and `/docs` disagree, `/docs` is right.

All answers are JSON in UTF-8 (Nepali text shows correctly). Errors come back as `{"detail": "..."}` in plain English.

## Logging in

1. `POST /api/auth/login` with phone or email + password.
2. If the account has an email, the answer says a code was sent. Send it to `POST /api/auth/login/verify`.
3. Both steps end with an `access_token`. Send it on every later call as the header `Authorization: Bearer <token>`.

On the `/docs` page, the **Authorize** button uses `POST /api/auth/token` (put the phone or email in `username`). It works for every account while `LOGIN_EMAIL_CODE` is off (the default since 3 Dec 2026); with it on, only for accounts without an email, such as admin accounts made by `create_admin`.

Who may call each endpoint:

- **Public**: no login needed.
- **Logged in**: any active account.
- **Farmer**, **Buyer**, **Admin**: only that role. The role is read from the database on every call.

Wrong role gives `403`. No or expired token gives `401`. If `JWT_SECRET` is missing or shorter than 32 characters, every logged-in endpoint answers `503`.

## Health

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/health` | Public | the server is running |
| GET | `/health/db` | Public | the database can be reached (`503` if not) |

## Accounts and security

Status: Proposed (security steps), Baseline (accounts and roles).

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/auth/otp/request` | Public | ask for a 6-digit code (sign-up or forgot password) |
| POST | `/api/auth/otp/verify` | Public | check the code; returns a proof token that works once |
| POST | `/api/auth/register` | Public | create a farmer or buyer account (needs the sign-up proof token) |
| POST | `/api/auth/password/reset` | Public | set a new password with a proof token |
| POST | `/api/auth/login` | Public | phone or email + password |
| POST | `/api/auth/login/verify` | Public | second login step: the emailed code |
| POST | `/api/auth/token` | Public | form login for the `/docs` Authorize button |
| POST | `/api/auth/remember` | Public | swap a "keep me logged in" token for a fresh login (the old token stops working) |
| POST | `/api/auth/logout` | Public | forget this device's "keep me logged in" token |
| GET | `/api/me` | Logged in | my own details |
| POST | `/api/me/phone/otp` | Logged in | send a code to confirm a phone number change |
| POST | `/api/me/phone/verify` | Logged in | check that code; returns a proof token |
| PUT | `/api/me/phone` | Logged in | change my phone number (proof token + current password) |
| POST | `/api/me/email/otp` | Logged in | send a code to a new email address |
| POST | `/api/me/email/verify` | Logged in | check that code; returns a proof token |
| PUT | `/api/me/email` | Logged in | add or change my email |

Codes are valid for 10 minutes. 5 wrong tries cancel a code. You must wait 60 seconds between codes, and at most 5 codes per hour go to one address. Forgot-password gives the same answer whether or not the account exists.

## Listings

Status: Baseline. Photos: Proposed. Since 3 Dec 2026 (Proposed): up to 5 photos, each listing answer also carries
`photos` (each photo's id and `added_at`, so buyers see how fresh it is), `farmer_stars` and `farmer_ratings`
(the farmer's average stars from buyers and how many ratings).

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/listings` | Farmer | create a listing (draft, or publish now) **with its photos**: `photos` = list of base64 JPEGs (max 5). Publishing needs at least one photo (422 without); a draft may have none. All photos are checked before anything is saved (since 4 Dec 2026) |
| GET | `/api/listings` | Logged in | browse active listings with stock left. Filters: `crop`, `district`, `min_price`, `max_price`, `limit`, `skip` |
| GET | `/api/listings/mine` | Farmer | my own listings in every status |
| GET | `/api/listings/{listing_id}` | Logged in | one listing (non-active ones only for the owner or an admin) |
| PATCH | `/api/listings/{listing_id}` | Farmer (owner) | edit |
| POST | `/api/listings/{listing_id}/status` | Farmer (owner), Admin | publish, pause or close; becoming active (publish or resume) needs at least one photo (409; since 4 Dec 2026) |
| POST | `/api/listings/{listing_id}/photos` | Farmer (owner) | add one photo (base64 JPEG, max 250 KB, up to 5 per listing; 3 until 3 Dec 2026). No video (too big for the free database) |
| DELETE | `/api/listings/{listing_id}/photos/{photo_id}` | Farmer (owner) | remove a photo; the last photo of a published (active) harvest cannot be removed (409; since 4 Dec 2026) |
| GET | `/api/photos/{photo_id}` | Logged in | the photo itself (draft listings only for the owner or an admin) |

Crops: `tomato`, `potato`, `cauliflower`, `cabbage`, `green_beans`. Units: `kg`, `crate`, `quintal`.

## Orders

Status: Proposed (the detailed step-by-step flow).

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/orders` | Buyer | ask to buy from a listing (stock is reserved at once) |
| GET | `/api/orders` | Logged in | my orders (farmer: orders for my produce; buyer: my purchases; admin: all) |
| GET | `/api/orders/summary` | Logged in | totals: orders by status, amount due, paid, balance |
| GET | `/api/orders/{order_id}` | Logged in | one order (only its farmer, its buyer or an admin) |
| POST | `/api/orders/{order_id}/accept` | Farmer | accept |
| POST | `/api/orders/{order_id}/reject` | Farmer | reject (stock goes back on the listing) |
| POST | `/api/orders/{order_id}/cancel` | Buyer, Farmer | cancel (buyer any time before delivery, farmer after accepting; only if no payment is recorded) |
| GET | `/api/orders/{order_id}/handover-code` | Buyer | the 6-digit code to show the farmer at delivery |
| POST | `/api/orders/{order_id}/deliver` | Farmer | record the delivered quantity (needs the buyer's handover code) |
| POST | `/api/orders/{order_id}/deliver/admin` | Admin | record a delivery when the buyer cannot show the code (logged) |
| POST | `/api/orders/{order_id}/delivery/confirm` | Buyer | "I received it" |
| POST | `/api/orders/{order_id}/delivery/dispute` | Buyer | "There is a problem" (an admin settles it) |
| POST | `/api/orders/{order_id}/delivery/resolve` | Admin | settle a disputed or unconfirmed delivery (logged) |

The order steps are drawn in `ARCHITECTURE.md`.

## Payments (records only)

Status: Proposed. No money moves through the app.

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/orders/{order_id}/payments` | Buyer, Farmer | buyer: record a payment (waits for the farmer); farmer: record money received (confirmed at once) |
| GET | `/api/orders/{order_id}/payments` | Logged in | the order's payment records (its farmer, its buyer or an admin) |
| POST | `/api/payments/{payment_id}/confirm` | Farmer | "yes, I received this" |
| POST | `/api/payments/{payment_id}/reject` | Farmer | "no, I did not receive this" (reason required) |
| POST | `/api/payments/{payment_id}/void` | Buyer, Admin | buyer: withdraw own unconfirmed record; admin: cancel any record (reason, logged) |

Methods: `cash`, `bank_transfer`, `esewa`, `khalti`, `other`.

## Ratings

Status: Baseline (farmers rate buyers). Buyers rating farmers: Proposed (3 Dec 2026).

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/orders/{order_id}/rating` | Farmer, Buyer | rate the other side once per order: the farmer rates the buyer after delivery; the buyer rates the farmer when the order is completed, or delivered and confirmed by the buyer (`app/rating_rules.py`) |
| GET | `/api/buyers/{buyer_id}/reputation` | Farmer, Admin, Buyer (own) | summary and a few anonymous comments |
| GET | `/api/farmers/{farmer_id}/reputation` | Logged in | what buyers said about a farmer: average stars, number of ratings, orders completed, a few recent comments without buyer names (Proposed, 3 Dec 2026) |
| POST | `/api/ratings/{rating_id}/hide` | Admin | hide an unfair or abusive rating (logged). No screen for this yet |

## Price offers (bargaining)

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). An offer only agrees a price; no money
moves. Rules in `app/offer_rules.py`: the buyer's first offer must be below the listed price and at least half of it;
after that each new price must lie between the two sides' last prices (nobody goes backwards); each side makes at most
3 offers; the other side has 48 hours to answer, or the offer ends by itself; one open offer per buyer per listing.
Every offer has a code (OF1001, ...) and may carry a short note (up to 100 characters). Phones stay hidden until a price
is agreed; then an order is made at the agreed price and both see each other's phone, as with any accepted order.

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/offers` | Buyer | first offer: `listing_id`, `quantity`, `price` (per unit), optional `note` |
| GET | `/api/offers` | Farmer, Buyer | my offers: `state` = `open` or `closed`, `limit`, `skip`; the answer also says how many wait for my answer (`waiting_for_me`) |
| GET | `/api/offers/{offer_id}` | Farmer, Buyer (own), Admin | one offer with all its moves, whose turn it is and when it ends |
| POST | `/api/offers/{offer_id}/counter` | Farmer, Buyer (whose turn it is) | a new price (`price`, optional `note`) |
| POST | `/api/offers/{offer_id}/accept` | Farmer, Buyer (whose turn it is) | agree the price on the table: reserves the stock and makes an order with status `accepted` at that price; the order carries `offer_code` and `listed_price_per_unit` |
| POST | `/api/offers/{offer_id}/decline` | Farmer | say no (optional `note`) |
| POST | `/api/offers/{offer_id}/withdraw` | Buyer | take the offer back (optional `note`) |

Closing a listing ends its open offers. Statuses: `open`, `agreed`, `declined`, `withdrawn`, `expired`, `ended`.

## Reports (complaints)

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Rules in `app/complaint_rules.py`.
A farmer or buyer can report a person they had an order or offer with, or a listing. The reported person is never told
who reported them. Reasons: about a farmer `not_as_shown`, `did_not_deliver`, `rude_or_abusive`, `other`; about a buyer
`did_not_pay`, `did_not_come`, `rude_or_abusive`, `other`; about a listing `not_as_shown`, `fake_listing`, `other`.
`other` needs a note. One open report per reporter and target. Codes CP1001, ...

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/complaints` | Farmer, Buyer | `target_type` (`user` or `listing`), `target_id`, `reason`, optional `note`, optional `order_id` |
| GET | `/api/complaints/mine` | Farmer, Buyer | my reports and what happened to them (the admin's reason is not shown) |
| GET | `/api/admin/complaints` | Admin | reports: `state` = `open` or `closed`; shows the reporter, the person's account status and how many open reports are about the same target; `order_id` when the report is about an order (so the admin can open that order's messages) |
| POST | `/api/admin/complaints/{complaint_id}/action` | Admin | `action` = `dismiss`, `warn` (the person sees the admin's reason in Updates; their warning count goes up), `suspend` (the person's account), `pause_listing` (listing reports only); `reason` (3+ characters) is required and written to the activity log as `complaint_<status>` |

## Shops, nearby search and road distance

Status: Proposed baseline (map-based discovery is in the synopsis). Live OSRM call tested on 24 Nov 2026 (smoke test and browser).

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/me/shops` | Buyer | all my shops, main shop first; `main_id`, `max_shops` (10). Several shops per buyer: Proposed, 4 Dec 2026 |
| POST | `/api/me/shops` | Buyer | add a shop (name, district Ilam/Jhapa, optional map location); the first one becomes main; 409 at 10 shops |
| PUT | `/api/me/shops/{id}` | Buyer | change one of my shops (404 for someone else's) |
| DELETE | `/api/me/shops/{id}` | Buyer | remove one of my shops; if it was main, the oldest other shop becomes main; returns the list |
| POST | `/api/me/shops/{id}/main` | Buyer | make this the main shop (Near me, Road distance and the map start from it); returns the list |
| PUT | `/api/me/shop` | Buyer | change the main shop, or save the first shop (older endpoint, kept) |
| GET | `/api/me/shop` | Buyer | the main shop (404 if none) |
| GET | `/api/nearby/listings` | Logged in | active listings near a point: `latitude`, `longitude`, `radius_km`, `crop`, `limit`. Buyers can leave out the position to use their shop |
| GET | `/api/nearby/route` | Logged in | straight-line distance and, if OSRM answers, road distance and driving minutes: `listing_id`, `latitude`, `longitude` |
| GET | `/api/nearby/shops` | Farmer, Admin | registered buyer shops nearby (positions rounded to about 1 km, no phone numbers) |

Listing positions are rounded to about 1 km unless the farmer chose to share the exact one. If OSRM cannot be reached, `/route` answers with `source: "straight_line"` instead of failing.

### One map per role, and place search (Proposed, added 25 Nov 2026)

**Pilot area (25 Nov 2026):** every location (farm, shop, listing, input shop, map centre, nearby search) must be inside Ilam or Jhapa (district outlines in `5_data_and_sources/geo/`), and every `district` field must be Ilam or Jhapa (`इलाम`, `झापा`, any capitals accepted); otherwise 422. `/api/map` also returns `area` (the two districts and their box). Place search only returns places in Ilam or Jhapa.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/map` | Logged in | `latitude`, `longitude` (default: my farm or my main shop, else Ilam), `radius_km` (default 30, at most 150). Answer: `me`, `listings`, `buyer_shops`, `input_shops`, `my_farms` (farmer's other farms), `my_shops` (buyer's other shops, 4 Dec 2026), each with `distance_km`, nearest first. **Farmer**: own listings (exact), buyer shops (rounded to about 1 km, no phone), active input shops (with phone). **Buyer**: main shop as `me`, other shops in `my_shops`, and active listings (rounded unless shared exactly), no other buyers. **Admin**: all three |
| GET | `/api/places/search` | Logged in | `q` (2–80 letters) → up to 6 places in Nepal from OpenStreetMap Nominatim, nearest to Ilam/Jhapa first. Cached; at most one call a second (Nominatim's rule); 503 when it cannot be reached |

## Market prices

Status: Baseline. Kalimati wholesale reference prices, not farm-gate prices. Every answer says so.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/prices/latest` | Public | latest Kalimati prices with date, unit, source and a stale flag. Each item has `item_name_ne` and `item_name_en` (Kalimati's own English name, empty when it has none yet; since 3 Dec 2026). Since 3 Dec 2026 each item also has `previous_date_bs`, `previous_avg` and `change_vs_previous_pct` (its own change since its own previous market day) |
| GET | `/api/prices/dashboard` | Public | one card per main crop: Kalimati's lowest and highest, and every variety with its own exact Kalimati price and its own change since its previous market day (no combined crop price since 3 Dec 2026). Varieties carry `item_name_en` like `/latest`. Since 3 Dec 2026 (Proposed): optional repeated `pick` (`crop:tomato` or `item:<item_key>`, at most 30) for the user's own main crops (at most 5), in that order; none = the 5 crops; `?pick=` alone = an empty list. Each card has `pick` and `kind` (`crop` or `item`). The answer also has `price_date_bs` and `all_items`: EVERY Kalimati item of the newest day with its own change (for the up / down / same counts) |
| GET | `/api/prices/history` | Public | for a chart: `crop`, `days` (default 14), optional `item` (an item_key). With `item`: that item's Kalimati min / max / average per date, and `crop` is not needed (any Kalimati item, since 3 Dec 2026); without `item`: the crop's lowest / highest per date |
| GET, PUT | `/api/me/price-picks` | Logged in (any role) | the user's own main crops on the price screen (Proposed, 3 Dec 2026): `{"picks": [...], "is_default": bool}`; PUT `{"picks": [...]}` keeps the order, drops repeats, **at most 5** (a 6th is refused: remove one first); an item Kalimati never listed is refused (422). Only for following prices: selling stays the 5 approved crops |
| POST | `/api/admin/prices` | Admin | enter a price by hand |
| POST | `/api/admin/market-prices` | Admin | enter a Kalimati price by hand when the reader fails |

Dates are Nepali (BS) dates exactly as Kalimati publishes them. `green_beans` = Kalimati's घिउ सिमी (लोकल / हाइब्रीड) (decided 25 Nov 2026).

Where the prices come from (25 Nov 2026): Kalimati has no API. `python -m app.kalimati.collector` reads today's public list (the backend does it every 6 hours when started with `PRICE_COLLECT_EVERY_HOURS=6`), and `python -m app.kalimati.backfill --days 365` read the past year once, one day per request at least 20 seconds apart. A copy is in `5_data_and_sources/kalimati/`.

## Messages on an order

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Rules in `app/message_rules.py`.
Everything stays in the app (no WhatsApp or Viber); the Call button stays. Messages are deleted 180 days after they
were sent (TTL index); at most 100 per order.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/orders/{order_id}/messages` | Farmer, Buyer of the order; Admin | messages oldest first (`by_role`, `by_name`, `quick` or `text`, `at`, `mine`), `can_write`, my `quick_replies`, `max_messages`, `text_max`. The admin gets 403 unless someone reported a problem about this order; each admin reading is logged as `order_messages_read`. Strangers get 404 |
| POST | `/api/orders/{order_id}/messages` | Farmer, Buyer of the order | either `{"quick": "call_me"}` (a ready-made message for my role: farmer `ready`, `bringing_now`; buyer `coming_now`; both `late`, `where_meet`, `call_me`, `ok`, `thanks`) or `{"text": "..."}` (at most 200 characters, spaces cleaned). 409 before the farmer accepts, after the delivery is confirmed, or at 100 messages; 422 for a wrong ready-made message or a long text |

## Calls inside the app

Status: Proposed (3-4 Dec 2026, the student's request; needs supervisor approval). Rules in `app/call_rules.py`.
The voice goes straight between the two phones or browsers (WebRTC, Flutter package `flutter_webrtc`); the server only
passes on the two "connection descriptions" (SDP: one offer, one answer) and keeps a small call record (who, which
order, when, how it ended). No voice is recorded or stored. The SDP texts hold the phones' network addresses, so they are
blanked as soon as a call ends. Call records are deleted 180 days after the call (TTL index). There is no push: the
other app hears about a call only while it is open (it asks `/api/calls/incoming` every 4 seconds).

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/calls/config` | Farmer, Buyer | `ice_servers`: STUN addresses from `CALL_STUN_URLS` and a TURN relay when `CALL_TURN_URL` is set in `.env`; **empty by default** (no outside servers, so calls connect only on the same network); `ring_seconds` (40), `check_in_seconds` |
| POST | `/api/orders/{order_id}/calls` | Farmer, Buyer of the order | `{"sdp": "v=0..."}` (the caller's offer). 201 with the call (`status` `ringing`). 409 unless the order is accepted or delivered, 409 when the caller or the other person is already in a call ("busy"), 422 for a description that does not start with `v=0` or is over 20,000 characters. Strangers get 404 |
| GET | `/api/calls/incoming` | Farmer, Buyer | `{"call": ...}`: a call ringing for me now, with the caller's offer in `sdp`, or `null` |
| GET | `/api/calls/{call_id}` | Farmer, Buyer of that call | the call now (`status`, `other_name`, `order_code`, `crop`, `i_am_caller`, `answered_at`, `ended_at`); the caller gets the answer in `sdp` once answered. Each read counts as "still here": when one side has not checked in for 20 seconds the call ends as `lost`. A ring ends as `missed` after 40 seconds; a call ends at the latest after 30 minutes |
| POST | `/api/calls/{call_id}/answer` | the person called | `{"sdp": "v=0..."}` (the answer) → `answered`. 409 when it is not ringing any more |
| POST | `/api/calls/{call_id}/decline` | the person called | → `declined` |
| POST | `/api/calls/{call_id}/end` | either side | while ringing: the caller → `cancelled`, the person called → `declined`; while talking → `ended`. Ending a call that has already ended just returns it |

Statuses: `ringing`, `answered`, then one of `ended`, `declined`, `missed`, `cancelled`, `lost`. The descriptions are
returned ending in one line break (CRLF), because browsers refuse one without it (found in the two-browser test,
4 Dec 2026).

## Updates (bell)

Status: Proposed. In-app only, no SMS or push.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/notifications` | Farmer, Buyer | recent updates (last 30 days, up to 40) and how many are new |
| POST | `/api/notifications/seen` | Farmer, Buyer | mark everything as seen |

Since 3 Dec 2026 (Proposed) the list also has price offers (`offer_new`, `offer_counter`, `offer_declined`,
`offer_withdrawn`, `offer_expired`, `offer_ended`; these items carry `unit` so the app can say "per kg"), the reporter's
closed reports (`complaint_closed`, `complaint_actioned`), and, for the reported person, `warning` and
`listing_paused_admin` with the admin's reason (never the reporter's name). An agreed price shows as the order's
"price agreed" step. Messages on an order show as `message`: only the newest one per order from the other side, with
`quick` (a ready-made message's key, shown in the reader's language) or the typed text in `note`.
Since 4 Dec 2026 (Proposed) a call inside the app that the person did not pick up (no answer within 40 seconds, or the
caller gave up while it rang) shows as `call_missed`, only for the person called, with the caller in `other_name`.

## Guide, input shops and crop reports

Status: Proposed. The app ships with no agronomy numbers; everything here is entered by the admin from verified sources.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/guides` | Logged in | published crop guides (admin sees drafts too) |
| GET | `/api/guides/{crop}` | Logged in | one crop's guide |
| PUT | `/api/admin/guides/{crop}` | Admin | save verified guidance for a crop |
| GET | `/api/input-shops` | Logged in | search the input-shop directory (availability and prices must be confirmed with the shop) |
| POST | `/api/input-shops` | Admin | add an input shop |
| POST | `/api/admin/input-shops/{shop_id}/active` | Admin | show or hide an input shop |
| POST | `/api/crop-reports` | Farmer | report a crop problem (text only) |
| GET | `/api/crop-reports` | Farmer, Admin | farmer: own reports; admin: all, filter by status |
| POST | `/api/admin/crop-reports/{report_id}/status` | Admin | mark reviewed, needs details or referred (logged) |

## Input requests (asking a shop for seed, compost, fertilizer)

Status: Proposed (added 25 Nov 2026). Input shops have no accounts, so the admin passes each request on by phone and keeps the status up to date. No prices or money. Rules: `app/input_order_rules.py`.

| Method | Path | Who | What |
|---|---|---|---|
| POST | `/api/input-orders` | Farmer | send a request to an active shop: `shop_id`, `items` (1–10 × name, quantity, unit), optional `pickup_by` and `note`. Code `IN1001`… At most 10 open requests per farmer |
| GET | `/api/input-orders` | Farmer, Admin | farmer: own requests; admin: all (with the farmer's phone), filter by `status` |
| POST | `/api/input-orders/{id}/cancel` | Farmer | withdraw, only while `requested` or `forwarded` |
| POST | `/api/admin/input-orders/{id}/status` | Admin | `forwarded` → `ready` → `collected`, or `not_available` / `cancelled` (these two need a reason). Logged in the activity log |

Statuses: `requested`, `forwarded` (passed to shop), `ready` (ready to collect), `collected`, `not_available`, `cancelled`. Every admin change shows in the farmer's Updates bell (`input_<status>`).

## Leaf scan

Status: Proposed. Results are hints with a confidence level, never a diagnosis.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/scan/status` | Farmer | is a model installed, and which crops it offers (only `["tomato"]` since 8 Dec 2026) |
| POST | `/api/scan` | Farmer | send one leaf photo (base64 JPEG, max 250 KB); returns best guesses. The photo is not stored |

Max 20 scans per hour per farmer. Answers `503` if the model files are missing from `1_backend_server/models/`.
With `crop: "tomato"` the tomato-only model (`tomato_scan.onnx`, trained on lab and field photos, 11 labels including leaf miner, 3 Dec 2026) answers when
it is installed; otherwise, and for every other crop or no crop, the all-crops model answers. The answer has
`model`: `"tomato_scan"` or `"crop_scan"`, and `test_accuracy` is that model's own number (for the tomato model: the
average accuracy on whole photo sets left out of training).

**Tomato only (8 Dec 2026, student's decision):** `crop` may only be `"tomato"`; a photo sent without `crop` is
checked as tomato. Any other crop gets `422` "Only tomato can be scanned. This project covers tomato only." The
all-crops model is used only as a fallback when the tomato model is missing, and then only its tomato labels are
used. `/api/scan/status` says `ready: false, reason: "no_supported_crop"` when no installed model knows tomato.

**`verdict` (8 Dec 2026):** `"likely"` needs 60 % or more **and** a label in the model's `sure_labels` list (in its
labels file; for the tomato model: healthy, late blight, yellow leaf curl virus). Any other label at 60 % or more is
`"unsure"`. A model without the list (the all-crops model) works as before.

## Admin

Status: Baseline (admin role), Proposed (these specific tools). Every change is written to the activity log.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/admin/stats` | Admin | platform counts |
| GET | `/api/admin/users` | Admin | list users; filter by role, status, name or phone |
| POST | `/api/admin/users/{user_id}/status` | Admin | suspend or reactivate a farmer or buyer (reason required) |
| GET | `/api/admin/orders` | Admin | orders needing attention: `issue` = `disputed`, `unconfirmed`, `unpaid` or `accepted` |
| GET | `/api/admin/activity` | Admin | what admins have done |

Other admin actions are listed in their own sections: settle a delivery, record a delivery, void a payment, hide a rating, enter prices, guides, input shops, crop reports, reports about people and listings (complaints).
Since 3 Dec 2026 `GET /api/admin/stats` also gives `complaints_open`, and `GET /api/admin/users` gives each person's `warning_count`.

## Zone-based Guide (my farm, crop practices from a book)

Status: Proposed (added 25 Nov 2026). Rules: `app/zone_rules.py`, `app/practice_rules.py`. Numbers come only from an imported CSV made from a government book (source and page on every row); farmers see a row only after an admin publishes it.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/zones` | Public | zone height limits in use (default Terai/besi < 800 m, mid-hills < 1800 m) |
| GET, PUT | `/api/me/farm` | Farmer | district, municipality, optional map location and height, optional zone choice. The server looks up the height from the location (Open-Meteo, location rounded to about 1 km) and works out the zone: farmer's choice > height > district |
| GET | `/api/practices` | Logged in | `crop`, `zone` (default: the farmer's zone), `all_zones=true`; admin `all=true` includes drafts. Answer has `current_month` (Nepali month, from the newest Kalimati list when recent) |
| POST | `/api/practices/{id}/amounts` | Logged in | `{area, unit}` with unit ropani, aana, bigha, kattha, dhur, hectare, sqm → compost, urea, DAP, MoP (kg) and seed for that area |
| POST | `/api/admin/practices/import` | Admin | `{csv, publish}`; all or nothing, errors by line; new rows are drafts unless `publish` (then also marked checked). Logged |
| POST | `/api/admin/practices/{id}/publish` | Admin | `{published, verified}`. Logged |
| POST | `/api/admin/practices/publish-all` | Admin | `{i_checked_against_the_book: true, crop?}` marks every unpublished row checked and published; refused (422) without the tick. Logged (added 25 Nov 2026) |
| DELETE | `/api/admin/practices/{id}` | Admin | Logged |
| POST | `/api/admin/input-shops/import` | Admin | `{csv}` with name, district, municipality, products, phone, latitude, longitude. Logged |
| POST | `/api/crop-reports/{id}/photo` | Farmer | one JPEG photo on their own report; only the farmer and admins can see it |

Crop reports now also carry `zone`, `altitude_m` (from the farmer's farm) and `photo_id`. Input requests accept the unit `g`.

## Crop diseases and pests from a book (tomato first)

Status: Proposed (supervisor list item 15), Implemented 2 Dec 2026. Backend: `app/routers/crop_problems.py`, rules in
`app/problem_rules.py`, data in `5_data_and_sources/tomato/` (Koshi Province Agriculture Diary 2083, printed pages 221-224
and 251-252; every medicine checked against Nepal's registered and banned pesticide lists). Rows load as unpublished drafts;
farmers and buyers see only what an admin has checked against the book page and published. A medicine whose strength
differs from the registered list (Bt) is "held": the admin sees it with the reason, others never do. A guide, never a diagnosis.

| Method | Path | Who | What |
|---|---|---|---|
| GET | `/api/problems` | Logged in | `crop` (e.g. `tomato`): published diseases and pests with their medicines (held medicines removed). Admin `all=true`: every row, drafts and held medicines included |
| GET | `/api/problems/{id}` | Logged in | one item, e.g. `tomato-T8`; `404` for farmers and buyers while it is not published |
| POST | `/api/admin/problems/load-book` | Admin | `{update: false}` loads the book CSVs as drafts (all or nothing, errors by line). Unchanged rows keep their state; a changed row is replaced (and becomes a draft again) only with `update: true`. Logged |
| POST | `/api/admin/problems/{id}/publish` | Admin | `{published, verified}`; publishing an unchecked item is refused (`422`). Logged |

Each medicine has `dose_as_printed` (exactly as in the book), `amount`/`unit`/`per_litres`, `when_as_printed`, `registered`,
`list_pages` (page in the PQPMC list 2081), `hazard` (worst WHO class: Ia, Ib, II, III, U), `hazard_level`, `held`, `page`.
The leaf scan's answer (`POST /api/scan`) now carries `book_key` on each guess when the book has advice for it
(early and late blight → `tomato-T1`, mosaic virus → `tomato-T2`, yellow leaf curl → `tomato-T3`), otherwise `null`.

## Profile pictures

Status: Proposed (4 Dec 2026, the student's request; needs supervisor approval). Rules in `app/avatar_rules.py`.
A person's picture is a ready-made drawing that ships inside the app (`preset:1` farmer with a hat, `preset:2` vegetable
basket, `preset:3` leaf, `preset:4` tractor; only the number is stored), their own photo (`photo:V`, where V changes
with every change so phones fetch the new one), or none (`null`: the app shows the first letters of the name).
`GET /api/me` and the login answers carry it as `avatar`. One photo per person is kept, in the `profile_photos`
collection under the user's own id (a new photo replaces the old; choosing a ready-made picture or removing deletes it).

| Method | Path | Who | Notes |
|---|---|---|---|
| PUT | `/api/me/avatar/preset` | anyone logged in | `{"preset": 1}` (1 to 4). Returns my user details with `avatar`. 422 for another number |
| PUT | `/api/me/avatar/photo` | anyone logged in | `{"image_b64": "..."}`: a JPEG of at most 60 000 bytes (the app makes it 400 × 400). Returns my user details (`avatar` = `photo:V`). 422 when it is not a JPEG or too large |
| DELETE | `/api/me/avatar` | anyone logged in | no picture again (initials). Returns my user details |
| GET | `/api/avatars?ids=a,b,c` | anyone logged in | `{"items": {"<user id>": "preset:2" / "photo:3" / null}}` for up to 60 ids. Only people whose name I can already see get their real value: myself; everyone for an admin; a farmer with an active listing; the other side of an order or price offer I am in. Everyone else is `null` |
| GET | `/api/users/{user_id}/avatar` | anyone logged in, same rule | the photo (`image/jpeg`, cached for a day; the app adds `?v=V`). 404 when there is none or I may not see it |

