# Krishak Sathi: status and final test checklist (updated 4 Dec 2026)

Labels: **Implemented** = code written. **Tested** = verified by running (where, how). **Proposed** = not in the approved synopsis, needs supervisor approval. **Pending** = not built.

## Start everything
`bash "/Users/AayushManRai/Krishak sathi/start_krishak.sh"`: builds the Flutter web app when it changed (about 1-2 minutes),
then starts one server for the API and the app, and opens http://localhost:8000. Stop it with `bash stop_krishak.sh`.
Phones on the same Wi-Fi: `bash phone_test.sh start`. If "Cannot reach the server": Atlas > Network Access does not list your
current IP, or the cluster is paused (`.venv/bin/python -m app.scripts.check_db` in `1_backend_server`).
Since 2 Dec 2026 the Flutter app is the only app (supervisor approved; the Streamlit app was removed). Older rows below that
mention Streamlit record what was tested in that app before its removal.

## Status
| Area | Implemented | Tested | Notes |
|---|---|---|---|
| Backend: accounts, listings, orders, payments (records only), ratings, admin, shop, nearby, price dashboard | yes | 140 unit tests + 75-check smoke test passed on your Mac (before the shop/nearby/route additions) | order/payment flow, ratings: Proposed (need supervisor approval) |
| Kalimati price collector | yes | real page read, 116 prices saved | wholesale reference prices; permission email still to send |
| Demo prices | yes | yes | remove before real use: `.venv/bin/python -m app.scripts.seed_demo_prices --remove` |
| Backend: road distance (OSRM) | yes | unit tests; **live call tested 24 Nov 2026** (smoke test `route source: osrm`; browser Near me) after the certificate fix | public demo server, light use only |
| Smoke test: shop, nearby, privacy rounding, route, extras, security | yes | ALL PASSED on your Mac (2026-11-21) | run: `.venv/bin/python -m app.scripts.smoke_test` (backend running) |
| App: language, login/sign-up, prices, listings, browse, order request | yes | worked on your Mac (login/sign-up confirmed) | |
| App: redesigned UI (phone layout, bottom menu, 5 tabs per role, status chips) from your 33-screen design | yes | screen tests with a stand-in Streamlit passed; **seen in a browser at phone size (375 × 812) on 24 Nov 2026**: fits the width, one-row bottom menu, menu hides while typing; NOT yet on a real phone | Proposed; small layout findings under "Hand test" |
| App: crop guide, input calculator, input shops, crop problem report (farmer); crop reports, guidance, shops, manual price entry (admin) | yes | stand-in tests only; backend unit-tested | Proposed; calculator shows amounts only from admin-entered verified numbers |
| App: Home page per role, green theme | yes | **tested in a browser at phone size, 24 Nov 2026** (farmer, buyer, admin; Nepali farmer home) | |
| App: order steps, payments, rate buyer | yes | **tested in a browser at phone size, 24 Nov 2026**: request → accept → wrong handover code refused → deliver → buyer confirms → payment recorded → farmer confirms → Completed → rating saved. Reject, cancel, dispute NOT tried | see findings under "Hand test" |
| App: buyer shop, nearby + map + road button, admin screens, listing location | yes | **tested in a browser at phone size, 24 Nov 2026**: shop with location, Near me map, listing location, admin home / users (suspend, reactivate) / activity log. Road distance only falls back to straight line (certificate problem, finding 14) | |
| Security: email codes at sign-up, forgot password, change number (login: password only since 3 Dec 2026), remember me, change number, buyer-farmer handover code | yes | backend: full smoke test passed on your Mac (all checks, 2026-11-21); screens: stand-in tests passed, sign-up code screen tried by hand; login code, remember-me cookie, profile change-number screens NOT yet tried in a browser | Proposed (needs supervisor approval); real email: **Tested 2 Dec 2026**: a forgot-password code requested through the running app arrived in the student's real Gmail inbox (sender "Krishak Sathi"); sign-up, login, add-email and change-number codes use the same sending code but were not yet tried by hand with a real inbox (see "2 Dec 2026: real email codes"); SMS adapters written, untried |
| Crop photos on listings (farmer adds up to 3, buyers see the first on browse; up to 5 since 3 Dec 2026, see below) | yes | 166 backend + 120 app tests pass; smoke test ALL 133 PASSED on your Mac (2026-11-21); screens not yet checked by eye | Proposed; stored in MongoDB, photo shrunk in the app |
| Add email to old account (Profile) and admin records a delivery when the buyer cannot show the handover code | yes | unit tests pass; smoke test ALL 133 PASSED on your Mac (2026-11-21) | Proposed |
| Updates list (bell on Home) for farmers and buyers: what the other side did on orders and payments | yes | 171 backend + 126 app tests pass; smoke test ALL 133 PASSED on your Mac (2026-11-21); bell screen not yet checked by eye | Proposed; in-app only (no SMS/push) |
| Leaf scan (camera with consent, or gallery photo; ~11 crops) | screens + backend + training scripts written; 182 backend + 132 app tests pass | first model TRAINED in Colab (50 classes, test accuracy 0.965 on lab-style photos) and installed; the model runs inside the server and answers a test JPEG through `POST /api/scan` (smoke test, 24 Nov 2026; a plain green test picture, so this says nothing about accuracy); the Scan screen is NOT yet tried in a browser and no real leaf photo has been scanned; tea + coffee added to the allowed crop list in code but the model that knows them is NOT trained yet; camera never opens without the farmer tapping Allow | Proposed (outside approved scope: needs supervisor approval). See 4_leaf_scan_model/README.md |
| Nepali text | first draft | no | needs a Nepali speaker |
| Tomato diseases, pests and medicines from the Krishi Diary (pages 154, 179, 221–224, 251–252), medicines checked against Nepal's registered and banned lists | data files (`5_data_and_sources/tomato/`); backend `/api/problems` (drafts, check, publish, held medicines); Flutter screens for farmer, buyer, admin; scan guesses link to the book (2 Dec 2026) | 8 backend unit tests and 3 Flutter widget tests pass; **smoke test 196 passed, 0 failed** against Atlas, including the 9 new tomato checks (2 Dec 2026). The smoke test left the 8 rows in the database as unpublished drafts. Browser check on 2 Dec 2026 (web app from start_krishak.sh, 800 px wide, student's admin account, real database): Diseases (book) tab lists the 8 rows (0 checked, 0 published) with pages and medicine counts, the held Bt dose in red with its reason; T8 page shows symptoms, cause, harm, care, 3 medicine choices with doses as printed, hazard and registration labels, safety and not-a-diagnosis notes; the reader list correctly says nothing is published yet; no console errors. Nothing was switched on. Not yet seen: a farmer or buyer account, the Nepali screens, a real phone. **Rows not yet checked by the admin** | Proposed (supervisor list item 15) |
| The app is Flutter only; Streamlit removed | `3_web_app_streamlit/` moved to the Mac's Trash; screen text moved to `2_mobile_app_flutter/tool/texts/i18n*.py` (export now also checks placeholders and empty texts); `start_krishak.sh` builds the web app and serves it with the backend on :8000 (2 Dec 2026) | export gave the same 910 texts per language, byte for byte; Flutter analyze clean, 46 tests pass; backend 295 tests pass; start script built and served the app, login page loaded in a browser, no console errors (2 Dec 2026) | supervisor approved Flutter on 2 Dec 2026 (item 11) |
| Today's Kalimati prices on the buyer / shop owner Home (crop cards + "Market prices" button to the full price screen), put back 3 Dec 2026 after it had gone missing from that Home | yes (`lib/features/home/home_screen.dart`, same section as the farmer Home) | `flutter analyze` no issues; **49 Flutter tests passed** on 3 Dec 2026 with the pretend backend, including a new test "buyer (shop owner): today's prices on Home open the full price screen". First browser try failed because the web app had not been rebuilt (old build of 2 Dec 21:49 was still served); rebuilt with `start_krishak.sh` at 11:31. Then the student logged in as a shop owner on the web app (localhost:8000, real backend): the server log shows Home loading `/api/prices/dashboard` (200, all 5 crops with real Kalimati prices dated 2083-08-17, no demo data) and the full price screen opening. Seen by the student; Claude checked only the server log, not the screen. Not yet on a phone | Baseline (prices for everyone); wholesale reference prices, not farm-gate; no new screen text |
| "Market prices" shortcut tile on the buyer / shop owner Home (first tile, opens the full price screen), 3 Dec 2026 | yes | **52 Flutter tests passed** (3 Dec 2026, pretend backend); web app rebuilt 11:42. **browser check 3 Dec 2026** (localhost:8000, Claude's built-in browser at 375 px, real backend, throwaway test shop owner made like the smoke test with the student's OK, then deleted: 1 user, nothing else was created): Home shows today's prices (5 crops, 2083-08-17, wholesale note) and the Market prices tile below the map card; the tile opens the full price screen. Later the same day the three shortcut tiles (Market prices, crop guide, input shops) were moved up, right under today's prices and above the shop and map cards, so they show on a phone without scrolling: widget test checks the tile is above the bottom menu at 400 × 860 (52 tests passed); web app rebuilt 11:52. **Browser check 3 Dec 2026** (Claude's built-in browser, 375 × 812, real backend, a second throwaway test shop owner made with the student's OK and deleted afterwards: 1 user, nothing else created): right after login the Market prices tile is on screen without scrolling, under today's prices; then crop guide, input shops, Shop location, map; the tile opens the price screen and the logo returns Home. Console: one "Cannot read properties of null (reading 'toString')" right after login, from the login screen's text box cursor timer (Flutter's EditableText) firing after that screen closed; not caused by these changes, nothing visible broke. **Fixed the same day:** `AppState` (`lib/state/app_state.dart`, `_leaveTextBoxes`) takes the cursor out of text boxes before logging in, logging out or a session ending, so the box stops blinking while still on screen. 2 new tests (`test/leave_text_boxes_test.dart`; both fail with the fix switched off), **54 Flutter tests passed**, web app rebuilt 11:58, login page loads with no console errors. **Browser check after the fix, 3 Dec 2026** (build 20261203120936, Claude's built-in browser, real backend, a third throwaway test shop owner made with the student's OK and deleted afterwards: 1 user, nothing else created): login at 375 px with Enter, logout with the cursor left in the Shop name box, login with the Log in button, a second logout the same way, then login at computer width with Enter: every screen switch worked and no new TypeError appeared (only the expected 404s for "no shop saved yet" and the missing favicon). The one TypeError still listed came from the old build (its function name `r1.cD` is `cB` in the new build). Because the error was intermittent, 5 clean switches make it very likely, not certain, that it is gone. Not yet on a real phone. Not yet on a real phone | Baseline (prices for everyone); no new text |
| Krishak Sathi logo in every title bar (and the side menu on wide screens): tapping it opens Home in every account; logged out it opens the login page, 3 Dec 2026 | yes (`KsTitle` / `HomeLogo` in `lib/widgets/common.dart`) | widget tests for farmer, buyer and admin (from the last tab and from the price screen); **browser check 3 Dec 2026** (localhost:8000, 375 px, logged out): logo shows on the price page and leads back to login, no console errors. Logged in (same (localhost:8000, Claude's built-in browser at 375 px, real backend, throwaway test shop owner made like the smoke test with the student's OK, then deleted: 1 user, nothing else was created)): logo on Home, price screen and Profile; from the price screen and from the Profile tab it opens Home; "Go to Home" hint on hover. Farmer and admin accounts checked by widget tests only | Proposed (small navigation change). Long titles are now cut with "…" on a 375 px phone (e.g. "Vegetable market pr…") because the logo takes room; Nepali text is a draft |
| "My location" help box: asks for the location straight away; when location is off or refused, a box explains it with a button straight to the fix (installed app: Turn on location / Allow location / Open settings; web: browser steps) and Try again; the "Finding..." spinner stops while the box is open, 3 Dec 2026 | yes (`locateWithHelp` in `lib/features/map/map_picker.dart`, used by all 4 My location buttons) | widget tests (https link, location off then on, permission refused then allowed). **browser check 3 Dec 2026** (localhost:8000, Claude's built-in browser at 375 px, real backend, throwaway test shop owner made like the smoke test with the student's OK, then deleted: 1 user, nothing else was created): the browser refused the location, so on the Map screen the box "Your location is needed" appeared with the browser steps, Try again and Not now; Not now closed it with no second message; the server log noted `pk_loc_denied_web` (reason only, no location). NOT yet tried: the installed app's Turn on location / Open settings buttons, a real phone, a browser that allows location | Proposed (supervisor list item 13); Nepali text is a draft |
| Kalimati item names in English when the app is in English (Kalimati's own English names, 112 items, paired by identical prices), Nepali in Nepali, 3 Dec 2026 | yes (`app/kalimati/english_names.py`, `item_names_en.csv`, price screens) | 367 backend + 59 Flutter tests passed; **checked in a browser at phone size, 3 Dec 2026**, English and Nepali, real backend | Proposed; see "item names in English" below |
| Bargaining (price offers): the buyer offers a lower price with a short note, the farmer accepts, offers another price or declines; up to 3 offers each, 48 hours to answer, first offer at least half the listed price; Kalimati reference shown in the offer form (wholesale, not farm-gate); an agreed price makes an order at that price; Call button once phones show, 3 Dec 2026 | yes (`app/offer_rules.py`, `app/routers/offers.py`, `lib/features/offers/offer_screens.dart`) | backend unit tests and smoke test (see "3 Dec 2026 (evening)" below); 2 Flutter widget tests; **browser check 3 Dec 2026** (375 × 812, real backend, throwaway farmer, buyer and admin, deleted afterwards): offer, too-low price refused, counter, accept → order at the agreed price. **Second browser check, 3 Dec 2026 (late evening)** (same set-up, new throwaway accounts, deleted afterwards): decline with a reason (buyer sees it in Updates and Finished), withdraw (reason box stops at 100 characters, the backend's limit, and accepts exactly 100), accept from Home → Price offers ("Yes, agree"), My orders then shows the new order without pressing refresh (bug found and fixed in this check), one open order per listing refused a second offer; Nepali offer form, Price offers and Updates looked at. Expiry after 48 hours and the 3-offer limit only by unit and smoke tests. Not on a real phone | Proposed (supervisor list item 19); no money moves; Nepali text is a draft |
| Buyers rate farmers (after the delivery is confirmed); farmer stars on listing cards; "What buyers say about this farmer" (no buyer names), 3 Dec 2026 | yes (`app/rating_rules.py`, `app/routers/ratings.py`, `lib/features/offers/trust_widgets.dart`) | unit tests, smoke test, widget test; **browser check 3 Dec 2026**: buyer rated the farmer 4 stars, farmer rated the buyer 5 stars, both reputation panels show the stars; the listing's 4.0 / 1 rating checked through the API, not by eye on the card | Proposed (supervisor list item 20) |
| Report a person or a listing (reasons fit the kind; "Other" needs a note); admin Complaints screen: dismiss, warn (the person sees the admin's reason, never who reported), suspend, pause the listing; every action logged, 3 Dec 2026 | yes (`app/complaint_rules.py`, `app/routers/complaints.py`, `lib/features/admin/complaints_screen.dart`) | unit tests, smoke test, 2 widget tests; **browser check 3 Dec 2026**: buyer reported the farmer, admin warned with a reason, farmer saw the warning in Updates; activity-log entry and warning count checked in the database. **Second browser check, 3 Dec 2026 (late evening)**: report a listing ("Other" refused without a note, sent with one), buyer reported the farmer and the farmer reported the buyer after a delivery; admin paused the listing (2-letter reason refused), dismissed one report and suspended the buyer, each with a reason; the database had the 3 activity-log lines with the reasons, the listing paused and hidden from Browse, the buyer suspended; the farmer saw "The admin paused one of your listings" with the reason and "your report ... was reviewed"; the suspended buyer could not log in ("This account has been suspended"); the Nepali Complaints screen and report form looked at | Proposed (supervisor list item 21) |
| Up to 5 photos per listing (was 3); each photo says when it was added ("Photo added today"); no video, 3 Dec 2026 | yes | smoke test (5 photos, sixth refused, dates); widget test; **browser check 3 Dec 2026**: listing card with 2 photos showed "Photo added today" and "Photo 1 of 2" (photos added through the API by the setup script, not through the Sell screen). **Second browser check, 3 Dec 2026 (late evening)**: the new arrow buttons on the photo (→ shows "Photo 2 of 2" and a ← button) and dragging the photo with a mouse both work (before the fix a mouse could not change the photo on the web) | Proposed (supervisor list item 3) |
| "Scan a leaf" button renamed "Scan the crop" (student's request), 3 Dec 2026 | yes (text only) | 64 Flutter tests pass | the model still knows only leaf photos (whole-plant scan is item 10, idea only) |
| Messages on an order between farmer and buyer: ready-made messages to tap (shown in each reader's language) or a short typed message (200 characters); open once the farmer accepts, read-only after delivery is confirmed; newest message in Updates; admin reads only reported orders (logged); 100 per order, deleted after 180 days; Call stays; no WhatsApp/Viber, no voice, 3 Dec 2026 | yes (`app/message_rules.py`, `app/routers/messages.py`, `lib/features/orders/order_messages.dart`) | 9 unit tests (409 backend tests pass), 10 smoke-test checks (273 passed, 0 failed), Flutter widget tests (72 pass); **browser check 3 Dec 2026 (night)**, see the section below | Proposed (supervisor list item 23) |
| Tap an update to open its page: order (also payments and missed calls), message (order with messages open), price offer, input request, my report; "listing paused" opens My listings; a warning stays as it is; Back returns to Updates, 4 Dec 2026 | yes (`lib/features/home/update_targets.dart`, routes in `lib/navigation/screens.dart`; no backend change) | 1 new screen test (82 Flutter tests pass); **browser check 4 Dec 2026** at phone size, see the section below. Report and input-request pages only by the screen test | Proposed (supervisor list item 24); Nepali text is a draft |
| Phone notifications for new updates: "Turn on" card in Updates; the app checks every minute while it runs and shows new updates in the notification area; a tap opens the update's page; not push (nothing while the app is closed), 4 Dec 2026 | yes (`lib/notify/`, `web/notify/sw.js`, `flutter_local_notifications`) | 2 new screen tests with pretend notifications; browser: the "blocked" message and the "opened from a notification" path checked; **no real notification shown yet** (not on a real Android phone, iPhone, or Chrome with notifications allowed) | Proposed (supervisor list item 25); Firebase push not built (separate decision) |
| Calls inside the app between farmer and buyer of an accepted or delivered order: "Call in the app" next to Messages, ringing screen with Answer / Decline, timer, Mute, Loudspeaker, End; missed calls in Updates with "Call back in the app"; voice straight between the two phones (WebRTC), nothing recorded, network addresses deleted when the call ends, records deleted after 180 days; phone Call button stays; after the first phone test: minimize to a bar (arrow button or **swipe down**), "Tap here to hear", **Loudspeaker** in the browser too; the sound meter tried in the afternoon was removed again on the student's request, 3-4 Dec 2026 | yes (`app/call_rules.py`, `app/routers/calls.py`, `lib/features/calls/`, package `flutter_webrtc` 1.7.0) | 9 unit tests (419 backend tests pass), 10 smoke-test checks (283 passed, 0 failed), screen tests with a pretend microphone (94 Flutter tests pass, 4 Dec 2026 evening); **two-browser tests 4 Dec 2026** (separate Chromes with a generated voice): connected, voice both ways; in the evening Loudspeaker (both sides), swipe down to minimize, tapping the words "Answer" and "End"; see the sections below. First phone test (Mac browser + phone): connected, but one voice did not come through; see the sections below. **Not across two networks, no relay server** | Proposed (supervisor list item 26); no push (the other app must be open); no STUN or TURN servers set up, so only on the same Wi-Fi; Nepali text is a draft |
| Profile pictures: 4 ready-made drawn pictures or my own photo (square, 400 px, one per person), change or remove any time; shown in the Home greeting, on Profile, and to others only where the name shows (listing, order and offer cards), 4 Dec 2026 | yes (`app/avatar_rules.py`, `app/routers/avatars.py`, `lib/widgets/avatar*.dart`, `lib/features/profile/profile_picture.dart`) | 9 backend unit tests, 10 smoke checks (298 passed), 5 Flutter screen tests; **browser check at phone size 4 Dec 2026** with throwaway accounts (deleted): choose, remove, Nepali, buyer sees farmer's photo on listing and order cards; **a real photo was not picked from a gallery or camera** (sent through the API instead); not on a real phone | Proposed (supervisor list item 27); Nepali draft |
| Several shops per buyer (shop owner): add, change, remove (asks first), choose the **main shop**; Near me, Road distance and the map start from the main shop, Near me can search around any other shop with a location, the map shows the other shops as "My other shop"; up to 10 shops; Ilam and Jhapa only; farmers still see each shop about 1 km from its place and never the phone number; the older one-shop endpoints keep working (they mean the main shop), 4 Dec 2026 | yes (`app/shop_rules.py`, `app/routers/shops.py`, `lib/features/shop/shop_screens.dart`, `lib/features/map/map_screen.dart`) | 8 new backend unit tests (444 pass), 10 new smoke checks (308 passed, 0 failed, against Atlas), 2 new Flutter screen tests (94 pass); **browser check 4 Dec 2026 (evening)** with a throwaway buyer (deleted): see the section below. Not on a real phone | Proposed (supervisor list item 28); Nepali text is a draft |
| Simpler navigation for shop owners and admins (the student found some screens hard to reach). Shop owner: 4 tabs (Home, **Buy**, Orders, Profile); the "Pay" tab is gone (it repeated the payments on each order and sounded like online payment): **Payment history** opens from Orders; Home has **Near my shop** (opens Buy on Near me), a tappable **My shops** card, tappable harvest previews with **See all**; the second "Market prices" tile is gone (the button beside today's prices stays); **My shops** is its own page (from Home, Profile, Near me when no shop is saved, and the map). Admin: **To do** tab (orders needing attention, complaints, crop reports, input requests) replaces "Reports"; Home tiles and "Needs attention" notes open the right list ("unpaid balance" opens the unpaid orders); More grouped into 3 sections with clearer names ("Crop guide (as farmers see it)"). Farmer navigation unchanged, 4 Dec 2026 | yes (`lib/navigation/screens.dart`, `lib/features/admin/todo_screen.dart`, `more_screen.dart`, `lib/features/home/home_screen.dart`, `lib/features/shop/shop_screens.dart`, `lib/widgets/common.dart`; 15 new texts in `tool/texts/i18n_navigation.py`; no backend change) | `flutter analyze` no issues, **96 Flutter tests pass** (2 new navigation tests; 7 tests changed to the new places); **browser check 4 Dec 2026 (night)**, headless Chrome at 500 × 582, real backend, throwaway buyer and admin (deleted afterwards): see the section below. Not on a real phone | Navigation only, no new feature (part of the redesigned app, supervisor list item 6); Nepali text is a draft |

## Final test (about 15 minutes)
1. Backend smoke test (backend running): `.venv/bin/python -m app.scripts.smoke_test`. Expect all PASS (139 checks on 2026-11-24 with the scan model installed). Note the line "route source: osrm" or "straight_line".
2. Create an admin: `.venv/bin/python -m app.scripts.create_admin` (asks name, phone, password).
3. After login you land on Home: check the numbers change as the steps below happen.
3b. In the app: farmer registers, adds a listing **with location ticked**, publishes.
4. Buyer (private window) registers, saves **My shop** with a location, opens **Nearby produce**: the listing should appear on the map; try **Road distance**.
5. Buyer orders 5 kg. Farmer accepts, records delivery. Buyer confirms delivery, records full payment. Farmer confirms payment. Order shows **Completed**. Farmer rates the buyer.
6. Admin logs in: Overview numbers, Users (try suspend/reactivate with a reason), Activity log shows it.
7. Switch language (Profile tab) and look for any English text left on the screens.

## Still open (yours or needing a decision)
- Reset the Atlas database password (it was shown in chat once); keep it only in 1_backend_server/.env.
- Supervisor approval for bargaining, buyers rating farmers, reports and messages on an order (items 19–21 and 23, 3 Dec 2026); a Nepali speaker (ideally a farmer and a shop owner) to read their new texts, especially the ready-made messages. Not yet tried on a real phone (the second check on 3 Dec was in the web only, as the student asked).
- Supervisor approval for tap-an-update-to-open-it and phone notifications (items 24 and 25, 4 Dec 2026). Try phone notifications on a real phone: the Android app (install a new build), and Chrome on the phone over the https link from `phone_test.sh` (allow notifications, then have the other side do something and wait up to a minute). Decide whether real push while the app is closed (Firebase Cloud Messaging: a Firebase project, server keys, backend changes) is worth it.
- Supervisor approval for calls inside the app (item 26, 4 Dec 2026). The first phone test connected but one voice did not come through: on the next try, press **Loudspeaker** on the phone that hears nothing and turn its volume up, and note whether the voice comes then (and whether "Tap here to hear the other person" appeared). Try a call on **two real phones** on the same Wi-Fi with the https link from `phone_test.sh` (both apps open; allow the microphone), then on two different networks. No helper servers are set up, so calls now connect only on the same Wi-Fi: across networks add a STUN server (`CALL_STUN_URLS`), and for mobile data a relay (TURN) server is usually needed: a decision about cost and a provider (`CALL_TURN_URL`, `CALL_TURN_USERNAME`, `CALL_TURN_PASSWORD`). Ask a Nepali speaker to read the call texts.
- Supervisor approval for profile pictures (item 27, 4 Dec 2026). Try **Upload a photo** on a real phone (gallery and camera) over the https link from `phone_test.sh`, and in a normal browser by choosing a picture file; check the photo looks right (cut to a square from the middle). A Nepali speaker to read the new texts (`tool/texts/i18n_avatar.py`).
- Decide: should suspending a person also cancel their open orders? (Now it does not; the admin handles them by hand.) Should order-history notes in Updates be shown in Nepali? (They are stored in English.)
- Atlas Network Access: add your IP again whenever your internet address changes.
- Supervisor approval for the Proposed items; send the Kalimati permission email; decide green-beans item and crate size.
- Not built: SMS delivery (adapters written, no account), a release Android/iOS app. (Input requests to shops were added on 25 Nov 2026, see the end of this file.) Crop guide/calculator exist but are empty until the admin enters verified numbers (Admin > More > Crop guidance).
- Known problems to check together: bottom menu look on a real phone/browser; Nepali text; admin cannot hide a rating from the screen; live road distance; new smoke-test parts not yet run.
- Before real use: remove demo prices and test data; use your own OSRM server for heavy use.

- Email sending: **working and Tested (2 Dec 2026)**: codes go to the user's own inbox through the student's Gmail. Still to try by hand in the app with a real inbox: sign-up, login, add email, change number. To change the sending Gmail later: `cd 1_backend_server && .venv/bin/python -m app.scripts.set_email --dialog`, then restart.
- Security gaps: HTTPS (also needed for the phone camera). Done since: 'add email to old accounts' and the admin 'record delivery' step.
- Leaf scan: first model installed; test it in the app after fixing Atlas Network Access. Tea/coffee need a retrained model (4_leaf_scan_model/README.md); until then the Scan screen offers only the crops the installed model knows.

## 4 Dec 2026: calls inside the app (Proposed, Implemented, Tested in tests and two browsers)

The student asked for calls between farmer and shop owner **inside Krishak Sathi** (many farmers find typing hard, and
they should not be sent to WhatsApp or Viber). Chosen: "Call inside the app", next to the phone's own Call button, which
stays because it works without internet.

**How it works:** WebRTC (Flutter package `flutter_webrtc` 1.7.0). The voice goes straight between the two phones or
browsers. The backend only passes on two short "connection descriptions" (SDP): the caller's offer and the answer. Each
app waits up to 4 seconds to collect its network addresses and then sends the whole description at once, so the
backend needs no extra messages. The person called hears about the call by asking `/api/calls/incoming` every 4 seconds
while the app is open (no push). During a call both apps check in every 2 seconds; a side silent for 20 seconds ends the
call as "lost". A ring lasts 40 seconds, then it is a missed call; a call ends after 30 minutes at most.

**Implemented:** `app/call_rules.py` (rules and the step table, plain Python), `app/call_schemas.py`,
`app/routers/calls.py`, indexes and a 180-day TTL in `app/order_indexes.py`, missed calls in Updates
(`app/feed.py`, `routers/notifications.py`), settings `CALL_STUN_URLS`, `CALL_TURN_URL`, `CALL_TURN_USERNAME`,
`CALL_TURN_PASSWORD` (in `.env.example`; all empty by default, so no outside servers are used and calls connect only on the same network). Flutter: `lib/features/calls/call_media.dart`
(microphone and connection) and `lib/features/calls/in_app_call.dart` (the call screen over the whole app, the "Call in
the app" button); the button on the order card and "Call back in the app" in Updates; texts in
`tool/texts/i18n_calls.py` (English + **Nepali first draft**); microphone permission in the Android manifest and the
iPhone Info.plist. **Privacy:** nothing is recorded; the descriptions (they hold network addresses) are blanked when
the call ends; the admin cannot call or read call descriptions.

**Tests run (4 Dec 2026):**
- `pytest`: **419 passed** (9 new in `tests/test_calls.py`: who may call, the step table, description checks, ring and
  silence time-outs, a full call, decline and cancel, strangers, busy, missed calls in Updates).
- Smoke test against the running server: **283 passed, 0 failed** (10 new call checks: settings, start, the farmer sees
  the ring with the offer, a stranger gets 404, a second call is busy, answer, the buyer gets the answer, hang-up, the
  descriptions are blanked, a missed call shows in Updates).
- `flutter analyze`: no issues. `flutter test`: **83 passed** (3 new, with a pretend microphone: buyer calls → answered
  → timer → mute → end; farmer answers an incoming call → the other side hangs up; microphone refused shows a message
  and sends nothing; a declined call does not ring again).
- **Two-browser test** on the student's Mac: a separate Chrome (no window, driven by a script) with Chrome's pretend
  microphone (a test tone), two pages as two people (buyer on `localhost:8000`, farmer on `127.0.0.1:8000`), real
  backend, a throwaway buyer, farmer and accepted order (all deleted afterwards). Buyer pressed Call in the app →
  "Calling... (their app must be open)" → the farmer's page showed "is calling you" within the 4-second check → Answer →
  **both connections "connected"**, about 400 audio packets received on each side in 10 seconds, the other person's
  voice playing in an audio element on each page, timers running; Mute switched the buyer's microphone off and Unmute on
  again; the farmer's End showed "Call ended" and closed both connections; a call the farmer gave up while it rang
  showed in the buyer's Updates as "Missed call in the app from ..." with **Call back in the app**; calling back rang
  the farmer, whose Decline showed "The other person did not take the call." on the buyer's page. All six call records
  of the test had their descriptions blanked.
- **Bug found by the two-browser test and fixed:** the server trimmed the last line break of each description, and
  Chrome refused it ("Invalid SDP line"). `check_sdp` now returns it with one line break at the end; a unit test checks
  this. (Claude's built-in browser could not be used for voice: it blocks the microphone.)
- One earlier try stayed on "Connecting..." while the server was restarted in the middle of the call; the retry with
  the server steady connected at once.
- **Not checked:** two real phones, two different networks, mobile data, a relay (TURN) server, a person hearing real
  speech, Loudspeaker on a real phone (the Android/iPhone app switches to the phone's loudspeaker; a phone browser
  cannot choose the loudspeaker, so it plays the voice about 3 times louder instead), swipe down with a finger, the
  Android/iPhone app builds with the new package.
- Supervisor approval for **several shops per buyer** (item 28, 4 Dec 2026). A Nepali speaker (ideally a shop owner) to
  read the new texts (`tool/texts/i18n_shops.py`). Not tried on a real phone.

### 4 Dec 2026 (afternoon): first phone test; minimize; sound meter (Implemented, Tested in tests and two browsers; the sound meter was removed again in the evening, see the next section)

**The student's phone test** (the https phone link; the server records show one side was this Mac's browser and the
other a phone): the farmer called the shop owner and the call connected (about 4½ minutes), but **the farmer's voice
did not reach the shop owner**. The two-browser test was repeated with a generated voice on each side (the browser's own
audio engine, a different pitch per side, because Chrome's pretend microphone gave unclear levels and a sound file was
not read): **voice flowed both ways** (received level about 0.8–0.95 on each side), so the connection code works and the
problem is on the phone side: the phone did not play the sound, or the sending device did not pick it up. Not yet
known which; the Mac's own microphone was checked (built-in, input volume 50).

**Changed (Implemented):**
- The other person's voice is now started on purpose in a browser (`lib/features/calls/call_sound*.dart`); before, the
  app relied on "autoplay", which a phone browser may ignore. If the browser still refuses, the call screen shows
  **"Tap here to hear the other person"**.
- **Sound meter** on the talking screen: "Your voice" moves when my microphone picks me up, "Their voice" when the other
  person's voice arrives (from the connection's own statistics), with the hint "If “Their voice” moves but you hear
  nothing, turn the volume up or hold the phone to your ear." This shows on the next phone test where the voice stops.
- **Minimize** (the student's request): an arrow at the top left folds the call into a green bar at the top (name, talk
  time, red End); the app can be used below it; tapping the bar opens the call again. Not offered while a call rings for
  me or has ended.
- Short phone screens: the call screen scrolls if needed, and below 600 px of height the initials circle is left out so
  End stays on screen.
- 6 new texts (English + Nepali first draft).

**Tests (4 Dec 2026):** `flutter analyze` no issues; `flutter test` **92 passed** (2 new: meter + "tap to hear" +
minimize → use the app → open again → End from the bar; the talking screen on a 320 × 568 phone with End on screen).
Backend unchanged. Web app rebuilt. **Two-browser test** (two separate Chromes, generated voices, throwaway accounts
deleted afterwards): both meters moved on both sides; the buyer's Mute emptied the farmer's "Their voice" bar; the
farmer minimized, opened Orders while talking (voice still arriving, level 0.95), opened the call from the bar, then
ended it from the bar: "Call ended" showed in the bar and on the buyer's screen. **Not yet checked on a phone.**
The Mac's Wi-Fi address changed during the session (now 192.168.1.76), so the phone link moved to
https://192.168.1.76:5443 (new test certificate).

### 4 Dec 2026 (evening): call screen (no sound meter, Loudspeaker, swipe down) and several shops per buyer (Implemented, Tested in tests and two browsers)

**The student's request:** remove "Your voice" / "Their voice" from the call screen, add a loudspeaker option, minimize
the call by swiping down, and check whether a buyer can add and remove several shops (it could not: one shop per
buyer, so it was built).

**Call screen (Implemented, Proposed item 26):**
- The sound meter is gone (and the code that read the levels every half second).
- **Loudspeaker** button between Mute and End, now also in a browser. Android/iPhone app: the phone's loudspeaker
  (flutter_webrtc `Helper.setSpeakerphoneOn`). Browser: a web page cannot choose the phone's loudspeaker, so the voice is
  sent to an output named "speaker" when the browser lists one, otherwise it is played **about 3 times louder** through
  the browser's own sound engine (`lib/features/calls/call_sound_web.dart`). Pressing it again goes back to normal.
- **Swipe down** on the call screen minimizes it to the bar (a short drag does nothing). The arrow button stays.
- The circle and the word under each call button are now **one button**: tapping the word "End" or "Answer" works too,
  and a screen reader says "End, button" once (found in the browser check: tapping the word did nothing before).
- Three buttons fit a 320-px-wide phone: each takes a third of the row and a long word wraps onto a second line.

**Several shops per buyer (Implemented, Proposed item 28):** Profile now shows **My shops**: a card per shop (name,
"Main shop" badge, district, place, Edit, **Make main shop**, **Remove** with a question first) and **Add a shop** (a page
with the same form as before). The first shop is the main one; removing the main shop makes the oldest other shop main.
Near me searches around the main shop and has **"Search around this shop"** to pick another shop that has a location.
The map starts at the main shop and shows the other shops ("My other shop"). Up to 10 shops. Backend: `GET/POST
/api/me/shops`, `PUT/DELETE /api/me/shops/{id}`, `POST /api/me/shops/{id}/main`; `GET/PUT /api/me/shop` keep working and
mean the main shop (Home used them until the navigation change the same night; it now reads `/api/me/shops`). Shops saved before today have no "main" mark: the oldest counts as main.
The database rule "one shop per buyer" (a unique index) is removed when the server starts; checked on Atlas after the
restart (no unique index on `shops` any more). Orders never pointed at a shop, so removing a shop changes no order.

**Tests (4 Dec 2026, evening):** backend `pytest` **444 passed** (8 new in `tests/test_shops.py`: add several, change,
make main, remove the main one, someone else's shop refused, at most 10, only Ilam and Jhapa, old shops without a mark,
Near me and the map start from the main shop). Smoke test against the running server and Atlas: **308 passed, 0 failed**
(10 new shop checks: second shop, list order, farmer refused, another buyer cannot remove it, make main, Near me and the
map start from it, rename, remove the main one). `flutter analyze` no issues; `flutter test` **94 passed** (2 new shop
tests; the call test now checks Loudspeaker on/off, a short drag that does nothing, swipe down to the bar, and tapping
the word under a button). Web app rebuilt with `start_krishak.sh`.

**Browser check (4 Dec 2026, evening)**, two separate headless Chromes on this Mac at about phone width, real backend and
Atlas, throwaway farmer, buyer and admin (all deleted afterwards, with their listing, order, 2 call records and shop):
- Shops: My shops showed "You have not added a shop yet"; added "BC Fresh, Ilam bazaar" (typed position) → card with
  "Main shop"; added a Jhapa shop (district chosen from the list) → no badge; **Make main shop** → it moved to the top
  with the badge; Near me searched around the Jhapa shop, "Search around this shop" switched to the Ilam shop and the
  search point moved to it, finding the test tomato listing 0.3 km away; the map centred on the main shop and listed
  the other one as "My other shop · 30.1 km away"; **Remove** on the main shop asked "Remove this shop?", then left only
  the Ilam shop, now main (database checked).
- Calls (generated voices, as before): the call screen showed no meter; **Loudspeaker** on the buyer's side muted the
  normal player and the voice flowed through the louder copy (sound level 0.67, sound engine running); off again → the
  normal player played; a short drag kept the call open, **swiping down** folded it into the bar with the app usable
  below while the voice kept arriving on both sides; tapping the bar opened it again. After the button fix: a call
  answered by tapping the **word** "Answer" connected; Loudspeaker on the farmer's side worked the same way (level 0.60);
  tapping the **word** "End" ended the call on both sides and closed the louder copy.
- **Not checked:** a real phone (finger swipe, the phone's loudspeaker in the Android/iPhone app, a phone browser's
  volume), two networks; the browser test had no output named "speaker", so the "send to the speaker output" path was
  not tried, only the louder copy.

## 4 Dec 2026 (late night): full check of everything, all 3 accounts, both languages, security (Tested)

The student asked for every feature to be checked for all 3 accounts, on different screen sizes, in English and Nepali,
with security (including calls and messages), and for anything broken to be fixed.

**Automated tests**
- Backend unit tests: **444 passed**. Smoke test against the running server and Atlas: **308 passed, 0 failed**.
- Flutter: `flutter analyze` no issues; **102 passed** (6 new: "every farmer / buyer / admin screen fits a small
  phone, a tablet and a computer", in English and in Nepali; each opens **every screen of the role** at 320 × 568,
  768 × 1024 and 1280 × 800, scrolls it to the end and fails on any layout overflow or error).

**What the size check found, and the fixes** (all found by the new test, all fixed, test passes since):
- Market prices, small phone (320 px): the Up / Down / Same / No data boxes were 1.3 px too wide (English and Nepali);
  the count now shrinks a little instead (`price_dashboard.dart`).
- Market prices, small phone, Nepali: a chart legend label ran 42 px past the edge; it now wraps.
- Market prices, tablet, Nepali: the "Add or remove" tile was 16 px too short for its text; now at most 3 lines, then "…".
- Admin Home, small phone, Nepali: a section title ran 45 px past the edge; it now wraps (`home_screen.dart`).

**Security probe** (a one-off script with throwaway farmer, 2 buyers and an admin, all deleted afterwards):
**50 checked, 0 failed.** Refused as they should be: no token, a made-up token, an unsigned ("alg: none") token, a
token signed with a wrong key, an expired token; a real buyer token that claims to be admin (roles come from the
database); signing up as admin; a login with a database trick (`{"$ne": ""}`); no password hash in any answer.
Messages: an outsider cannot read or write on someone else's order, the admin cannot write, no messages before the
farmer accepts, a very long message is refused (HTML in a message is stored as plain text, and the app shows it as text).
Calls: no call before the order is accepted, the admin cannot start or read a call, an outsider cannot call about the
order, read the call (its connection details), answer, decline or end it, and it does not ring for them; the caller
cannot answer their own call; a fake connection description is refused; the details are blanked when the call ends.
Accounts: a suspended user's token stops working and they cannot log in; 8 wrong passwords lock the account (429).
Files: `/.env`, `/.git/config`, `app/config.py` and path tricks (`..`, `%2e%2e`) never return settings or code.
Another website cannot call the API from a browser (CORS). Public listings never show the farmer's phone number.
- **Worth knowing (not a fault):** `/docs` (the API test page) is open. Useful for the defence demo; switch it off
  before a public launch. The login lock is kept in memory, so it resets when the server restarts (already noted in
  `app/security.py`).

**Real browser** (headless Chrome on this Mac, 500 × 582, real backend and Atlas, after rebuilding the web app): logged
in as each throwaway account and opened **every screen of the role by its address**, first in English, then in Nepali
(switched on Profile): farmer 21 screens, shop owner 14, admin 15, so 100 screen visits. **No browser console errors.**
The only failed server call on any screen was `404 /api/guides/tomato`, which is expected: no guide sheet is published
yet and the screen handles it. A screenshot of the admin's price screen in Nepali showed the fixed boxes.

**Not checked tonight:** a real phone; a new voice call (the call code has not changed since the two-browser call test
earlier on 4 Dec, and its security was re-checked above); screens that need an id from a list (one offer, one report,
one input request, one crop problem) were reached only in the screen tests, not by address in the browser.

## 4 Dec 2026 (night): simpler navigation for shop owners and admins (Implemented, Tested in tests and the web)

The student said the navigation felt complicated, especially for the shop owner and the admin. What was confusing, and
what changed (farmer navigation unchanged; no backend change):

**Shop owner (buyer)**
- The **"Pay" tab** repeated the payments already on each order card, and its name suggested online payment (payments
  are records only). Removed; **Payment history** is now a button on Orders (under Price offers). 4 tabs: Home,
  **Buy** (was "Browse"), Orders, Profile.
- **My shops** sat at the bottom of Profile and the Home "Shop location" card could not be tapped; the Home tip pointed
  to a "My shop" that did not exist. Now My shops is **its own page**, opened from a tappable **My shops** card on Home
  (shows the main shop and "+N more"), a button on Profile, "Add my shop to search around it" on Near me when no shop
  has a location, and the map's "Set my shop" / "Change" buttons.
- Home showed **"Market prices" twice** (button beside today's prices and a tile). The tile made way for **Near my
  shop**, which opens Buy straight on the Near me tab. Tiles now: Near my shop, Price offers, Choose crop guide, Farm
  input shops.
- The **harvest previews** on Home did nothing when tapped. They now open Buy, and the section has **See all**.

**Admin**
- Crop problem reports were the "Reports" tab, while complaints, problem orders and input requests sat among 10 tiles
  under More. Now one **To do** tab holds all four lists with tabs at the top: Orders, Complaints, Crop reports, Input
  requests (`lib/features/admin/todo_screen.dart`; each list is the same page as before).
- The Home tiles and the **Needs attention** notes open the right list; "Orders with unpaid balance" opens the orders
  list with **"Delivered, balance unpaid"** already chosen (found in the browser check: it first opened on "Disputed
  deliveries" and said nothing needed attention; fixed and checked again).
- More had look-alike pairs (Crop guidance vs Choose crop guide; Input shop directory vs Farm input shops). Now 3
  sections: **Information you publish** (Crop guidance, Input shop directory), **See what users see** (Crop guide (as
  farmers see it), Input shops (as farmers see them), Map), **Records and account** (activity log, Profile).

**Why Updates stays under the bell:** the update pages and phone notifications open `/home/...` addresses, so moving
Updates to a tab would break them.

**Tests (4 Dec 2026, night):** `python3 tool/export_strings.py` wrote 1168 texts per language (15 new in
`tool/texts/i18n_navigation.py`; changed: "Browse" tab → "Buy", the Home "no shop" line and the shop-owner tip).
`flutter analyze` no issues; `flutter test` **96 passed** (2 new: the shop owner reaches My shops from Home, Near my
shop with the add-shop button, Payment history from Orders and the Profile button; the admin's To do lists, the unpaid
note opening the unpaid orders, More's sections. 7 older tests now go the new way). Backend not changed, so backend
tests were not rerun. Web app rebuilt with `start_krishak.sh`.

**Browser check (4 Dec 2026, night)**, headless Chrome on this Mac at 500 × 582, real backend and Atlas, throwaway
buyer, farmer and admin (all deleted afterwards with their listing, 2 photos and the test shop):
- Shop owner: 4 tabs; the My shops card said "No shop added yet. Tap here to add one." → My shops page with Back →
  added a shop (typed Ilam position) → Back → the card showed the shop's name; **Near my shop** opened Buy on Near me,
  searching around that shop; **See all** opened Buy on All harvests; Orders → **Payment history** (with Back);
  Profile → **My shops** button opened the page.
- Admin: tabs Home, To do, Users, Prices, More; the unpaid note opened To do → Orders with "Delivered, balance unpaid"
  and the one real unpaid order (only looked at, not changed); Complaints, Crop reports and Input requests each opened;
  More showed the three sections.
- The map pictures inside Near me showed OpenStreetMap's "Access blocked" in this test browser (headless Chrome says
  "HeadlessChrome" to the map server). Not caused by this change (the map address is unchanged); the browser check of
  27 Nov 2026 in a normal browser showed the map. Not rechecked in a normal browser today.
- **Not checked:** a real phone; Nepali text of the new labels is a draft for a Nepali speaker.

## 4 Dec 2026: tap an update to open it; phone notifications (Proposed, Implemented, Tested in tests and the web)

The student asked for two things: new updates should also show in the phone's own notification area, and tapping an
update (in Updates or in a phone notification) should open the page it is about.

**How updates reach the app (unchanged):** the bell and Updates read `GET /api/notifications` (`app/feed.py`). Each
item has a `kind` and an `order_id`, which is really the id of whatever it is about: an order, a price offer, an input
request or a complaint. So no backend change was needed.

**Tap to open** (`lib/features/home/update_targets.dart`): `updateRoute` turns an update into a page address. New pages
that take an id, on the Home tab under Updates so Back returns there: `/home/order?id=` (also opens the messages for a
"new message" update), `/home/offer?id=`, `/home/input_request?id=` (farmers; reads the farmer's newest 50 requests,
because the server has no "one request" address), `/home/complaint?id=` (my report; the admin's reason stays hidden
from the reporter, as on the server). "The admin paused one of your listings" opens My listings. A warning has no page
of its own, so tapping it does nothing. Each update now has a small icon for its kind, and a line "Tap an update to open
its page."

**Phone notifications** (`lib/notify/`): chosen approach is the app checking for itself, not push.
- `update_watcher.dart`: after the person presses **Turn on** in the "Notifications on this phone" card, the app reads
  `/api/notifications` every minute (and when it comes back to the screen), for farmers and buyers. Updates newer than
  the last one it saw become notifications, in the reader's language (more than 3 at once become one "N new updates"
  that opens Updates). The first check on a phone only remembers where the list is, so old updates are not repeated.
  The on/off choice is saved on the device.
- Android and iPhone: `flutter_local_notifications` 22.3.3 (`phone_notifications_native.dart`). Version 23 was tried
  first, but the Android build failed: it needs Android SDK 37 and a newer Android Gradle plugin (9.1) than this
  project has, so the app stays on 22.3.3 (same Dart API). Android needed "desugaring" switched on in
  `android/app/build.gradle.kts`; iOS needed one line in `ios/Runner/AppDelegate.swift`.
- Web: the browser's own notifications (`phone_notifications_web.dart`) with a tiny service worker
  `web/notify/sw.js` (scope `notify/`, so it does not replace Flutter's own). Tapping a notification brings the app's
  tab to the front and opens the page; if the tab was closed it opens the app with `?ks_open=<page>`. The package's own
  web part was not used: it replaces Flutter's service worker (which then reloads the page) and does not bring the
  tab to the front.
- What works where (honest): Android app while open and for a while after switching away; iPhone app in practice only
  while open; web only on the https link with permission (Chrome on Android and computers; iPhone only for a site
  added to the Home Screen); the plain http link cannot show them, and the card says so. Nothing arrives while the app
  is closed: that needs Firebase Cloud Messaging (not built; separate decision).

**Tests run (4 Dec 2026):**
- `flutter analyze`: no issues.
- `flutter test`: **82 passed** (3 new: tap each kind of update and check the page it opens, including Back and a
  warning that stays; turn on → a new update becomes a phone notification with the right text and page → tapping it
  opens the order → more than 3 become one summary; a blocked phone shows the "allow in settings" message and no
  button). One older test needed a short wait because the new card makes the Updates list longer.
- Backend: not changed, so `pytest` was not needed.
- Android: `flutter build apk --debug` **builds** (after moving to version 22.3.3). The app was not installed on a phone
  or emulator, and the iOS app was not built (no check on an iPhone or the simulator).
- A last full `flutter test` run after the version change: **83 passed** (the 83rd is a new price test from another
  session).
- Web app rebuilt with `start_krishak.sh`; `/notify/sw.js` is served.
- **Browser check at phone size (375 × 812)**, Claude's built-in browser, real backend, a throwaway buyer and farmer
  made for the check (an accepted order, a ready-made message, a counter-offer; all deleted afterwards):
  bell showed 3 new; Updates showed the card, the hint and the icons; tapping the offer opened offer OF1049 with its
  buttons; Back returned to Updates; tapping the message opened order KS1137 with its messages already open; tapping
  "accepted" opened the order. Opening `/?ks_open=<offer page>` (what a tapped notification does when the app is
  closed) and logging in went straight to the offer. One bug found and fixed in this check: `?ks_open=` stayed in the
  address, so reloading would open the offer again.
- **Not checked:** a real notification appearing. That browser blocks notifications (the card correctly said
  "blocked"), and no real Android phone or iPhone was used. Still to try: Chrome on a phone over the https link, and
  the Android app on a phone.

## 3 Dec 2026 (night): messages on an order (Proposed, Implemented, Tested in the web)

The student asked what happened to calling and messaging between farmer and shop owner, and decided: keep **both**
Call and messages, because many farmers find typing hard, and keep everything **inside Krishak Sathi** (no WhatsApp or
Viber buttons). Calling inside the app was not built that night (it was added on 4 Dec 2026, see above); Call opens the phone's own dialer, as before.

**Implemented:** `app/message_rules.py` (rules, plain Python), `app/message_schemas.py`, `app/routers/messages.py`
(`GET`/`POST /api/orders/{id}/messages`), indexes in `app/order_indexes.py` (one TTL index deletes messages after 180
days), the newest message from the other side in Updates (`app/feed.py`, `routers/notifications.py`), `order_id` on
admin complaint items; Flutter `lib/features/orders/order_messages.dart` (Messages button on the order card, the sheet
with ready-made messages and a text box, the admin's read-only view), Updates "Open messages" button, admin Complaints
"Messages on this order" button; texts in `tool/texts/i18n_messages.py` (English + **Nepali first draft**).

Rules: messages open with the phone numbers (order accepted) and can be written while the order is accepted or
delivered, then only read. Ready-made messages are saved as a key (for example `call_me`), so each person reads them in
their own language. A typed message is at most 200 characters (only spaces counts as empty). At most 100 per order
("Please call instead"). The admin may read them only for an order someone reported; each reading is written to the
activity log as `order_messages_read`. No voice messages.

**Database space (the student asked whether to free it):** about 18 MB of the free 512 MB were in use on 3 Dec 2026;
the largest part is the Kalimati price history (`market_prices`, about 38,000 rows, about 13 MB). Nothing needs
freeing. A text message is a few hundred bytes, and the 100-per-order cap and the 180-day deletion keep it small;
video would have been the real problem (not built).

**Tested:**
- 9 new backend unit tests (`tests/test_messages.py`); **409 backend tests passed**.
- Smoke test against Atlas with the new messages section (ready-made and typed, cleaning, own/other, wrong role 422,
  201 characters 422, stranger 404, admin 403 without a report, the message in the farmer's Updates, the admin reads a
  reported order and it is logged): **273 passed, 0 failed**.
- Flutter: 2 new widget tests (buyer taps a ready-made message and types one; admin read-only view) and the Updates
  test extended; `flutter analyze` no issues; **72 Flutter tests passed**. The admin complaints test now scrolls to
  the Warn button, which moved down under the new button.
- **Browser check in Claude's built-in browser at phone size (375 × 812), real backend, throwaway accounts** (deleted
  afterwards, with their order, report, 3 messages and activity line): buyer opened order KS1126 → Messages, tapped
  "I am coming to collect it now." and typed "I will come at 10 am to the bus park."; farmer, in **Nepali**, saw the
  bell count, the message in Updates with "Open messages", read the buyer's ready-made message in Nepali (the typed one
  stays as written), and replied "Please call me" with one tap; after the farmer reported the buyer about that order,
  the admin (English) opened "Messages on this order" and saw all three messages read-only with names and roles; the
  activity log had "Read the messages of order KS1126".

**Found during the check:** the web app on :8000 had been built (by another session's restart at 23:26) while the
screen files were still being edited, so the admin button was missing at first; `start_krishak.sh` thought the build
was up to date. Rebuilt and checked again. The real "Potato · pahade" listing was not touched (100 kg, active).

**Not tested:** a real phone; reaching 100 messages and the 180-day deletion in real time (unit test and the index
setting only). Messages are not pushed to the phone: the other side sees them in Updates or with the Refresh button.

## 3 Dec 2026 (evening): bargaining, ratings both ways, reports, 5 photos

All Proposed (the student's request through the main Claude session; need supervisor approval, items 3 and 19–21).
The student chose: offers with a short note instead of free chat (phones and a Call button once a price is agreed), no
video (5 photos instead, because the free database is 512 MB), farmer stars on listings, and photo dates.

**Implemented:** backend rules in plain Python (`offer_rules.py`, `rating_rules.py`, `complaint_rules.py`), routes
(`routers/offers.py`, `routers/complaints.py`, farmer reputation in `routers/ratings.py`), Updates items for offers,
reports and warnings (`feed.py`); Flutter screens (`lib/features/offers/`, `lib/features/admin/complaints_screen.dart`,
changes in listings, orders, Home and admin); all new screen text in `tool/texts/i18n_bargain.py` (English + Nepali
draft, 1041 texts per language).

**Tested (3 Dec 2026, on the student's Mac):**
- Backend unit tests: **389 passed** (`pytest -q`), including the new rule tests and an Updates test for offers.
- Smoke test against the running server on :8000 and Atlas: **262 passed, 0 failed** (offers, counter, accept → order,
  decline, withdraw, one open offer per buyer, buyer rates farmer, farmer reputation, 5 photos and the sixth refused,
  reports, admin warn, suspend and pause); temporary data deleted.
- Flutter: `flutter analyze` no issues; **64 tests passed** with the pretend backend (5 new: buyer offer, farmer
  counter and accept, buyer rates and reports the farmer, photo dates and Updates, admin warns).
- **By hand in Claude's built-in browser** at 375 × 812, web app from `start_krishak.sh`, real backend and Atlas, with a
  throwaway farmer, buyer and admin made like the smoke test (deleted afterwards: 3 users, 1 listing, 2 photos, 1 offer,
  1 order, 2 ratings, 1 report, 1 activity-log entry): buyer saw the listing with "Photo added today · Photo 1 of 2" and
  "No ratings yet"; offer form with the Kalimati reference ("NOT the farm-gate price"); Rs 25 refused ("Enter a price
  from Rs 30 to Rs 59.99"); Rs 45 with a note sent (OF1007); farmer saw it in Updates and Price offers, countered Rs 55
  with a note; buyer accepted → order KS1107, 10 kg × Rs 55, "Price agreed by bargaining (OF1007). Listed price was Rs 60
  per kg", both phones and a Call button; after delivery (done through the API) buyer rated the farmer 4 stars and
  reported him ("not as shown" + note, CP1006); admin Home showed the waiting report, the Complaints screen showed it,
  Warn with a reason moved it to Finished; farmer saw "Warning from the Krishak Sathi admin (CP1006)" with the reason
  and no reporter name; farmer rated the buyer 5 stars. Checked in the database: `complaint_warned` in the activity log,
  the farmer's warning count 1, listing stars 4.0 from 1 rating, 10 kg reserved.
- **Fixed after that check** (same evening): Orders reloads after coming back from Price offers (it showed old numbers);
  the accept box's button says "Yes, agree" (it repeated the question); Updates say "per kg" (was "per unit"); stars are
  icons, not the ★ character, which the web font could not always draw (also in the older buyer-reputation panel);
  "1 rating"; the admin's Warn and Pause buttons are readable (dark text on dark green before); shorter reason label
  with a help line; "Complaints waiting for review: 1". After the fixes: 389 backend and 64 Flutter tests passed, the
  smoke test above, web app rebuilt; "per kg" and the star icons seen in the browser. The new button text, the Orders
  reload and the admin buttons were not looked at again by eye (the button text is in a widget test).

**Second browser check (3 Dec 2026, late evening, in the web only: the student asked not to test on the phone this
time).** Claude's built-in browser at 375 × 812, web app from `start_krishak.sh`, real backend and Atlas, new throwaway
farmer, buyer and admin (deleted afterwards: 3 users, 1 listing, 2 photos, 4 offers, 2 orders, 1 payment record,
3 reports, 4 activity-log lines; a check of every collection found nothing left, and the real "Potato · pahade" listing
was not touched). Seen working:
- Photos: → and ← buttons, and dragging with a mouse.
- Decline with a reason (OF1014): buyer sees it in Updates and under Finished.
- Withdraw (OF1015): the reason box stops at 100 characters and exactly 100 is accepted.
- Accept (OF1016, OF1017; the offer and the farmer's counter were made through the API): "Yes, agree" box with the
  total and the phone note; orders KS1112 and KS1113 at Rs 55 per kg with "Price agreed by bargaining", farmer's phone
  and Call. A second offer while an order on the same listing is still open is refused (409), as designed.
- Reports after a delivery (delivery and a Rs 550 cash record done through the API; a record only, no money moved):
  buyer → farmer (CP1013), farmer → buyer (CP1014, the farmer gets different reasons: did not pay, did not come).
- Admin: "Complaints waiting for review: 3"; amber Warn and Pause buttons; reason box with the help line; a 2-letter
  reason refused; Pause listing (CP1012), Dismiss (CP1013), Suspend (CP1014). Database: 3 activity-log lines with the
  reasons, listing paused, buyer suspended. Browse no longer shows the paused listing. The farmer's Updates: listing
  paused with the reason, "your report ... was reviewed; the admin took action", offers "per kg". The suspended buyer
  cannot log in. The admin reactivated the buyer from Users (Nepali screen).
- Nepali: login, Home, Price offers (both tabs), Updates, report form, Complaints, Users, offer form (opened on the real
  Potato listing only to look; nothing sent).

**Found in the second check and fixed (Implemented, Tested):**
- After agreeing a price from Home → Price offers, My orders still said "No orders yet" (the earlier fix only covered
  opening Price offers from the Orders page). Now an agreed price tells the app the orders changed and the Orders page
  reloads wherever it was opened (`AppState.ordersRound`). The farmer accept widget test now opens Orders first and
  checks Orders loads again; it fails with the fix switched off. Seen in the browser: KS1113 appeared at once.
- "Still bargaining" said "No price offers yet." even when finished offers existed; it now says nothing is being
  bargained right now and that finished offers are under Finished (new text `offers_none_open`, English + Nepali draft).
- "Off" switches (What buyers say, buyer reputation, payments) showed no knob, because the theme's light line colour
  was used for the knob; off switches now use the darker grey (`lib/theme.dart`). Seen in the browser.
- A reason that was too short showed a cut-off message ("Please write a reason (at l..."); the message now wraps
  (`errorMaxLines` in `askText`). Seen in the browser.
After the fixes: `flutter analyze` no issues, **65 Flutter tests passed** (one of the 65 was added by another session
working in the same folder at the same time), **389 backend tests passed**, web app rebuilt. The smoke test was not run
again (no backend change in this round).

**Not tested:** a real phone (Call opens the phone's dialer only on a phone), an offer expiring after 48 hours in real
time, the 3-offer limit in the browser.

**Known, not changed:** in Nepali, the small grey line under order Updates ("Price agreed by bargaining ...",
"Delivered, accepted and fully paid.") stays in English, because the backend stores order-history notes as English text
(true for all order updates, not only bargaining). Suspending a person does not cancel their open orders (KS1113 stayed
"accepted"); the admin decides about those by hand.

The server on :8000 stopped once between two turns of the check (clean shutdown in `logs/backend.log`, no error); it
was started again with `start_krishak.sh`.

## Phone layout (23 Nov 2026)
- IMPLEMENTED, NOT YET TESTED ON A PHONE: 3_web_app_streamlit/theme.py and 3_web_app_streamlit/nav.py were changed so the app fits phone screens: bottom menu is one row of five buttons (no st.columns), columns stay side by side, 44px touch targets, 16px input text (no iPhone zoom), popups and file upload fit the screen, bottom menu hides while the keyboard is open, wide screens show a centred phone-width column.
- TEST (pending): on a phone open Home, Sell, Orders, Guide, Scan, Profile (farmer) and Buy, Orders, Profile (buyer; the Pay tab was removed on 4 Dec 2026); check nothing overlaps the bottom menu and no text is cut off. Also try a small phone or a narrow browser window (320 px wide).

## Test run (23 Nov 2026, on your Mac, no database needed)
| Suite | Command | Result |
|---|---|---|
| Backend unit tests | `cd 1_backend_server && .venv/bin/python -m pytest -q` | 212 passed, **2 failed** |
| Streamlit screen tests (stand-in Streamlit) | `cd 3_web_app_streamlit && ../1_backend_server/.venv/bin/python -m pytest -q` | 132 passed |
| Flutter tests | `cd 2_mobile_app_flutter && flutter test` | 10 passed on 23 Nov (before the restructure broke the build); 18 passed on 24 Nov after the fixes; **26 passed** on 24 Nov after all screens were built; 27 after the font and icon; 30 after the user-testing fixes (24 Nov, evening); 32 after the visual redesign (24 Nov, late evening); 35 on 25 Nov; **36 passed** after the zone Guide (25 Nov, evening) |

- The 2 backend failures: `test_otp_flow.py::test_proof_works_once` and `test_peek_does_not_use_up_the_proof`. They fail inside the test's fake database (`tests/fake_mongo.py` raises `DuplicateKeyError` with no arguments, which pymongo 4.20.1 rejects). **Fixed on 24 Nov 2026**, see "Fixes" below.
- The smoke test was not run today (it needs the backend connected to Atlas).

## Flutter app (Proposed, updated 24 Nov 2026, afternoon)
| Part | Implemented | Tested |
|---|---|---|
| Language choice, login (password + emailed code), keep me logged in, log out, prices, profile, menu | yes | **Android emulator and web, real backend, 24 Nov 2026** (test accounts, deleted afterwards), plus widget tests |
| All other Streamlit screens: sign-up, forgot password, listings + photos, browse + Near me map, orders, handover code, delivery, payments, ratings, guide, calculator, input shops, crop reports, leaf scan, updates, admin screens | **yes (24 Nov 2026)** | Web: a full order from listing to "Completed, fully paid" and a rating; admin suspend/reactivate with reasons in the activity log. Emulator: camera photo upload, leaf scan request, map + road distance, admin on a phone. Not tried with a real code: sign-up, forgot password, phone/email change. Not sent: crop report, guidance, manual price. Details: "Hand test, 24 Nov 2026 (afternoon)" below |
| Responsive layout (phone / tablet / computer) | yes | web at 768 px (2 columns, dialogs) and 1280 px (side menu with labels); emulator phone (bottom menu, 1 column, bottom sheets); widget test for side menu vs bottom bar |

See `2_mobile_app_flutter/README.md`.

### Flutter build was broken, fixed 24 Nov 2026
On 23 Nov another session moved the Flutter screens into `lib/features/` with a new `router.dart` ("Phase 0") but did not finish: `main.dart` still pointed at the deleted `lib/screens/` files, `AppState.unitLabel()` was missing and `test/strings_test.dart` used an old name. The app could not build (11 errors). Fixed: `main.dart` now uses the stage routers from `router.dart`, `unitLabel()` added, text tests rewritten for the two text tables, 3 new widget tests. `flutter analyze`: no issues; `flutter test`: 16 passed (18 after the Profile fixes below).

### Also tested through the API on 24 Nov 2026 (while making the test accounts)
- Sign-up with an emailed code (code read from `logs/backend.log`): works.
- Forgot password (code → proof → new password): works; the old password is refused afterwards.

### Found on the emulator (24 Nov 2026)
- FIXED 24 Nov: Profile's **Email** label stayed English in Nepali mode. It now uses the new Flutter-only text key `email` ("Email" / "इमेल"; Nepali is a first draft like the rest).
- FIXED 24 Nov: on Profile a long email address broke in the middle of a word. `KsRows` (`widgets/ks_widgets.dart`) now works like `.ks-row` in `3_web_app_streamlit/theme.py`: label and value share a line when they fit, otherwise the value moves under the label in one piece.
- Both fixes tested: `flutter test` 18 passed (2 new layout tests, and the language test now checks "इमेल"); seen on the Android emulator in Nepali and English with a test account (deleted afterwards).
- The Pixel 10 Pro XL emulator (3 GB) froze after about 15 minutes ("Process system isn't responding"); use a lighter emulator for long tests.

### Not tested yet
- The Streamlit phone layout was tested in a browser at phone size instead of the emulator's Chrome (see "Hand test" below).
- The Flutter app on a real phone.

## Fixes (24 Nov 2026)
Found on 23 Nov while writing the docs, fixed on 24 Nov. Tested with unit tests only (`1_backend_server`: 218 passed, `3_web_app_streamlit`: 132 passed, 24 Nov 2026). Smoke test not re-run.
- The 2 failing backend tests now pass. The fake database in `tests/fake_mongo.py` now gives `DuplicateKeyError` a message, as pymongo 4.20 requires. The app code did not change.
- `OSRM_URL` can now go in `1_backend_server/.env` (`app/config.py`, `app/routing.py`). A value set in the terminal still wins. 2 new tests.
- SMS settings `SMS_TOKEN`, `SMS_SENDER`, `SMS_URL` are now defined in `app/config.py`, so `OTP_DELIVERY=sparrow` or `aakash` gives a clear "SMS sending is not set up" (503) instead of crashing. 2 new tests. Sending a real SMS is still untried (no account).

### Smoke test (24 Nov 2026, on your Mac, backend connected to Atlas)
- First run: 137 passed, **1 failed**: "scan answers a JPEG with guesses". Cause: the smoke test sent a fake JPEG (the 4 JPEG start bytes + filler). That is enough for listing photos, but the scan really opens the picture, so the server rightly answered 422 "The photo could not be read". Earlier runs never reached this path because no model was installed (they only checked for 503). The server code was right; the smoke test was wrong.
- Fix (`app/scripts/smoke_test.py`): when a model is installed, send a real 224 x 224 JPEG made with Pillow and check for guesses for the chosen crop; and a new check that the broken JPEG is refused with a clear 422.
- Second run: **139 passed, 0 failed.** `route source: straight_line`, so the live OSRM road distance is still not tested.

## Hand test, 24 Nov 2026 (later the same morning)

### Flutter app on the Android emulator: buyer and admin
- Buyer (test account, signed up with an emailed code): emailed-code login, "Buyer / Shop owner" home, tabs Home, Browse, Orders, Pay, Profile; Browse and Pay show "Coming to the app soon"; Profile; log out. **Tested.**
- Admin (test account made like `create_admin`, no email): password-only login, tabs Home, Users, Prices, Reports, More; More → "Orders needing attention" opens with a Back arrow, Back returns to More; Profile inside More. **Tested.**
- Test accounts deleted afterwards.

### Streamlit app in a browser at phone size (375 × 812), checklist steps 3 to 6
**Tested and working:** language screen; farmer and buyer sign-up with the emailed code; farmer home; add a listing with a location → review → publish ("Active", stock 50 kg); buyer home; save shop with a location; Browse → Near me with the OpenStreetMap map (shop and listing pins, 3.5 km straight line); Road distance falls back to the straight line without breaking; order 5 kg (review shows Rs 200; stock drops to 45 kg); farmer accepts (phone numbers appear only now); a wrong handover code is refused; delivery recorded with the right code; buyer confirms delivery; buyer records a Rs 200 cash payment ("waiting for farmer to confirm", Paid stays Rs 0); farmer confirms → order **Completed**, fully paid; farmer rates the buyer (saved, 201); admin home overview.

**Finished after the database came back (11:10):** admin Users list; suspend the test buyer (an empty reason is refused); the suspended buyer is sent back to the login screen on their next tap; reactivate; both actions appear in the admin activity log with the reasons; farmer switched to Nepali: Home, Sell, Orders, Guide and Profile show no English apart from names; farmer and admin log out. **Checklist steps 3 to 7 done.** All test data deleted afterwards (3 users, order KS1043 with its payment and rating, listing, shop, 2 admin log entries, codes).

**Found, not fixed yet:**
1. FIXED 24 Nov. Sign-up code screen said "Verify your phone number" / "this number is yours", but the code goes to the **email**.
2. FIXED 24 Nov. Language screen said it can be changed "from the side menu"; it is in the Profile tab now.
3. FIXED 24 Nov. Near me said "Road routes are not built yet", but every listing has a Road distance button.
4. FIXED 24 Nov (new `loc_help_shop`). Shop form tip said "long-press your **field**" (copied from the farmer form).
5. FIXED 24 Nov. After saving the shop, "You have not saved a shop yet." is still shown above "Shop saved." (status not refreshed).
6. FIXED 24 Nov (drawn inside the card). Near me: the "3.5 km away" line and Road distance button sit above each card, so they look like part of the card above.
7. FIXED 24 Nov (`nav._scroll_to_top`). Switching tabs kept the scroll position, so a new screen can open scrolled to the bottom.
8. FIXED 24 Nov (`nav.draw` shows a pending message once, on the next screen; logout clears it). Messages from one screen showed on a later one ("Saved. Status: Active." appeared on the Orders screen).
9. FIXED 24 Nov (order history, Updates list and activity log now show Nepal time, `i18n.local_time`). Order history times were in UTC ("04:40" when it was 10:25 in Nepal).
10. FIXED 24 Nov ("Rating saved. Thank you."). No message after saving a rating (it was saved).
11. FIXED 24 Nov (`toolbarMode = "viewer"`). Streamlit's own "Deploy" button and developer menu show at the top (hide before a demo: `toolbarMode = "viewer"` under `[client]` in `.streamlit/config.toml`).
12. FIXED 24 Nov (hidden with CSS in `theme.py`). Streamlit's "Press Enter to submit form" hint covers part of the password box on a phone.
13. FIXED 24 Nov (search on its own row). Admin Users: the three filters are squeezed into one row; the search box sits lower than the others.
14. FIXED 24 Nov (`routing.py` uses the `certifi` bundle; checking stays on; `certifi` added to requirements.txt). **Road distance never worked on this Mac**: the OSRM server answers (curl: HTTP 200), but the backend's Python cannot check its certificate (`CERTIFICATE_VERIFY_FAILED`, `app/routing.py` uses `urllib` without a certificate bundle). Fix: run Python's "Install Certificates.command", or let `routing.py` use the `certifi` bundle (already installed with httpx). Never turn certificate checking off.
15. My testing tool could not tick Streamlit checkboxes, radio buttons or switches by tapping (in desktop mode too), so I set them directly. Probably a tool quirk; tick one by hand on a real phone to be sure.

16. FIXED 24 Nov (backend sends `X-Account-Status: suspended`; the app shows its own text in English or Nepali, also on a login attempt). A suspended user was sent back to the login screen without being told why ("This account is suspended" would help).
17. FIXED 24 Nov. Admin: the Reactivate popup still held the suspend reason, so the wrong reason can be logged by accident.
18. FIXED 24 Nov. Admin: with no reason, the red message only repeated the label "Reason (required, it is logged)".
19. FIXED 24 Nov (new `target_label` in `GET /api/admin/activity`; actions in words, English and Nepali). Admin activity log did not say **which** user was suspended or reactivated (only "(user)"), shows code words ("user_suspended") and UTC times.
20. FIXED 24 Nov (popup replaced by "You have rated this buyer for this order."). After "Save rating" the rating popup stayed open with no message (finding 10).

**Atlas connection dropped twice during the test:** the Mac's public address changed (103.191.131.32 → 103.191.131.135). Atlas → Network Access must allow the new address; you allowed 103.191.131.0/24 (Active at 11:10) and the rest of the test ran without problems.

### Fixes after the hand test (24 Nov 2026)
Fixed findings 1, 5, 9, 14, 16, 17, 18 and 19 above.
- Tests: backend **225 passed** (7 new), Streamlit **140 passed** (8 new), Flutter **18 passed** (`flutter analyze` clean; `texts.g.dart` regenerated with `tool/export_strings.py`).
- Smoke test after restarting the servers: **139 passed, 0 failed**, `route source: osrm` (first live road distance).
- Checked in the browser at phone size with a test buyer and admin (deleted afterwards): "Check your email" sign-up screen; shop status after saving; Near me road distance answered by OSRM; empty-reason message; empty Reactivate box; suspended notice on the login screen and on a login attempt; activity log line "11:23 · Streamlit Test Admin · Account suspended · Streamlit Test Buyer (+977…)".
- Nepal time in order history and the Updates list uses the same helper but was only checked by tests, not by eye.
- New Nepali text (first draft, needs review): `act_*` action names, `admin_reason_needed`, `acct_suspended`, `session_ended`, and the changed `sec_reg_title` / `sec_reg_help`.
- Second round the same day: findings 2, 3, 4, 6, 7, 8, 10, 11, 12, 13 and 20 fixed. Streamlit tests **143 passed** (3 new: rating, one-time message, language screen text); Flutter 18 passed (texts re-exported). Checked in the browser at phone size with a test buyer and admin (deleted afterwards): Profile wording, no Deploy button, Enter hint hidden, new scroll-to-top (400 px → 0 after a tab change), distance inside the Near me card, new Near me note and shop tip, admin filters on two rows, "Done." shown on the Users screen and not after logout. The rating change was checked by tests only (no order this round).
- Also found and fixed: an old unused duplicate `rate_saved` text key; a scan found no other duplicate keys.
- Still open: finding 15 (tick a checkbox by hand on a real phone). Clean-up for later, suggested by the project's Streamlit skill: the app still uses the deprecated `use_container_width` in many places, and much of `theme.py` styles Streamlit through internal `data-testid` names, which can break when Streamlit is upgraded.

## Hand test, 24 Nov 2026 (afternoon): all Flutter screens

Built: every remaining Streamlit screen moved into the Flutter app, and the layout made to fit phones, tablets and computers (see `2_mobile_app_flutter/README.md`). The Streamlit app was **not** removed (that needs supervisor approval).

Tested against the real backend and Atlas with three test accounts (farmer, buyer, admin; all deleted afterwards with everything they created: order KS1047, its payment, rating, listing, photo, 2 admin activity rows, login codes).

- **Web** (Flutter web in the app's browser): farmer at 1280 px and buyer at 768 px in two tabs. Farmer published a tomato listing; buyer ordered 5 kg (Rs 200) from Browse; Near me showed the OpenStreetMap map with pins; farmer accepted; buyer saw the handover code; farmer recorded the delivery with it; buyer confirmed; buyer recorded Rs 200 cash; farmer confirmed it → **Completed, fully paid**; farmer rated the buyer; Pay tab showed "fully paid". Guide, input shops (empty), Profile and switching to Nepali worked. Admin at 768 px: home figures, suspend and reactivate the test buyer with reasons (both in the activity log in Nepal time), prices with the Kalimati and demo-data notes, reports (empty), orders needing attention (empty), guidance form. **Tested.**
- **Android emulator** (phone): language, login with emailed code for farmer and buyer, password-only admin; farmer home, updates, listings; a camera photo added to the listing (the buyer then saw it); leaf scan with the camera (server answered; the picture was not a leaf, so "the app cannot tell"); orders; buyer home, Browse, Near me map and road distance; admin home and users. **Tested.**
- Found and fixed during the test:
  1. "Try again", pull-to-refresh and the new Refresh button crashed in debug builds (`setState` was given a function that returned a Future) in `widgets/ui.dart` and `prices_screen.dart`. Fixed; covered by a widget test.
  2. Rating an order that was already rated (for example on another device) showed a red error and left the form open. Now the form closes and says "You have already rated this order". New widget test.
  3. The leaf scan consent said "your browser will ask" inside the phone app. The app now uses its own text ("your phone may ask"; Nepali is a first draft).
  4. With a mouse there was no way to reload a list (pull-to-refresh needs a finger). List screens now have a Refresh button in the title bar.
- Tests after the fixes: Flutter `flutter analyze` no issues, **26 passed**; backend **225 passed**; Streamlit **143 passed**.
- Small notes (same in Streamlit): the farmer home showed "nothing confirmed yet" next to "Payments still to receive: Rs 0", and the app forgot "you rated this order" after logout. **Both fixed 27 Nov 2026** (see the full check below).
- Not tested: a real phone, iOS, a release build, sign-up / forgot password / phone change finished with a real code, sending a crop report, saving guidance or a manual price (no verified numbers), the web app offline (Nepali font and map tiles need internet).


### Nepali font and app icon (24 Nov 2026, evening)
- Bundled **Noto Sans Devanagari** (Regular + Bold, SIL Open Font License, from the official Noto project) in `2_mobile_app_flutter/assets/fonts/` and set it as the fallback font in `lib/theme.dart`, on the web only (phones have their own Nepali font; on Android it also changed the English letters, so it was limited to the web). Fixes Nepali showing as boxes on the web while a font downloaded.
- New app icon (white leaf on the app green) for Android (including the adaptive icon), iOS and web, made with `tool/make_icon.py` and `flutter_launcher_icons`. Replaces the Flutter logo on the home screen and the Android start screen.
- Checked: web (the font loads from the app itself, no font download from the internet; Nepali shows on the language screen), Android emulator (new icon in the app list and on the start screen; Nepali and English look as before).
- Tests: `flutter analyze` no issues, **27 passed** (1 new: font bundled and used on the web).

## Fixes from the user's phone testing, 24 Nov 2026 (evening)

The student tested the Flutter web version on iPhones over Wi-Fi and left 7 comments on screenshots in Canva. All are **Implemented** in the Flutter app only (the Streamlit app is unchanged). These are layout and wording changes; no business rules or backend code changed.

| # | Comment | What changed | Tested |
|---|---|---|---|
| 1, 2 | "I don't understand the handover code", and a code with letters was given but the box takes digits only | The handover code is always 6 numbers. The letters were the **order number** (KS…), which is a different thing. Buyer: the code is now in a large green box titled "Handover code for order KS…", with a line saying it is not the order number. Farmer: the box is now "Handover code (6 numbers)", accepts numbers only (letters cannot be typed, at most 6), and says "Ask the buyer to open order KS… in the Orders tab of their app". Both sides have a "How does the handover code work?" panel with the 3 steps. The error now appears under the box instead of below the form, where the keyboard hid it. | Widget test (numbers only, 6 at most, error, steps, buyer's code shown). **Not yet seen on a phone with a real order.** |
| 3 | No show/hide option on the password | An eye button on every password box: login, sign-up, the two boxes in Forgot password, and change password in Profile. | Widget test; web at phone size (375 px) in the app's browser: the text showed and hid. |
| 4–7 | Price screen should be as engaging as ShareHub (pages 1–4), adapted to Krishak Sathi rather than copied | Main crops tab: a dark green Kalimati market summary (date plus counts of crops up, down, same and with no data); the wholesale-price note; a sideways row of crop cards with price and change; one crop in focus (large typical price, change badge, lowest/highest, a trend chart with 1 week / 2 weeks / 1 month / 2 months buttons and a lowest-to-highest band; touch or hover shows one day's prices); a colour-coded table of all 5 crops (tap a row to show it). All items tab: a table (item, low–high, average) instead of separate cards. Same backend data as before. Not taken from ShareHub: the pie chart and the turnover/volume tables, because Kalimati prices have no turnover or volume data. | Widget test; web at 375 px in the app's browser against the real backend (**demo prices**). Long crop names cut off and range buttons on two lines were found and fixed. Nepali text not looked at on screen. |

New Flutter-only texts (`pd_*`, `ho_*`, `pw_show`, `pw_hide`), English and Nepali. The Nepali is a first draft and needs a Nepali speaker to review it.

Tests: `flutter analyze` no issues, **30 passed** (3 new: handover box, price screen, password eye). The web build (`2_mobile_app_flutter/build/web`) was rebuilt, so phones using `phone_test.sh` get the new version after reloading the page.

## Visual redesign of the Flutter app, 24 Nov 2026 (late evening)

Asked by the student after testing: "the vegetable logos look cheap", and the new price screen too; make the app attractive and responsive. **Implemented** in the Flutter app only (Streamlit unchanged). Look and layout only: no business rules, backend code or data changed.

- **Vegetable pictures:** the emoji icons (which looked different on every phone) are replaced by drawn pictures of the five approved crops: tomato, potato, cauliflower, cabbage, green beans (`lib/widgets/veg_art.dart`, drawn in code, so there are no picture files or licences). Any other crop shows a plain leaf. They are used on the price screen, home screens, listing cards, order cards, Guide, the admin order monitor, login and the language screen. No emojis are left in the app's screens.
- **Theme** (`lib/theme.dart`): softer background and lines, cards with rounded corners and a soft shadow, taller buttons and input boxes, a green focus line, a white bottom menu with a shadow, rounded dialogs and bottom sheets, floating messages.
- **Shared pieces** (`lib/widgets/ks_widgets.dart`, `ui.dart`): green gradient header with leaf shapes, the app's leaf logo (`BrandMark`), status chips with a dot, note boxes with an icon, number tiles, shortcut tiles, info pills, price tags.
- **Screens:** language screen and login (green header with the logo and the five vegetables; on a computer the login is split into a green panel and the form); farmer, buyer and admin homes (greeting with initials and the updates bell in the header, today's prices as crop cards, coloured shortcut tiles, payments card, tip box); listing card (photo across the top, vegetable picture, large price, info pills, solid Order button); order card (vegetable picture, amount/paid/balance tiles, phone icon); price screen (redrawn header, crop cards that fill the width on a tablet or computer, smooth chart line, a range switch, the Low–High column hidden on narrow phones); Profile (green header with initials); side menu with the logo on wide screens.
- **Checked in the app's browser on 24 Nov 2026** against the real backend, with a test farmer and a test buyer (made like the smoke test, then deleted with everything they created: 2 users, 2 listings, 1 order): language screen, login, prices, farmer home, Sell, Orders, buyer home, Browse, the buyer's handover code, and Profile at phone size (375 px); buyer home at tablet size (768 px); prices, buyer home and login at computer size (1280 px); login and prices in Nepali. Found and fixed during the check: the market header squeezed the title, uneven shortcut tiles, "Cauliflower" broken mid-word in the table. **Tested** in the browser only; not yet seen on a real iPhone or Android phone. Admin screens were only checked by widget tests this time.
- Tests: `flutter analyze` no issues, **32 passed** (2 new: every vegetable picture draws at all sizes, and a named picture is read out by screen readers).

## 25 Nov 2026: real Kalimati prices, input requests, remaining build items

Asked by the student: Kalimati has no API, so take about a year (or 3 months) of price data; then build everything that is left.

| Item | Label | What changed | Tested |
|---|---|---|---|
| Past Kalimati prices | Implemented, Proposed tool | `app/kalimati/backfill.py` asks Kalimati's public price page for one day at a time, newest first, at least 20 s apart (the site warns fast callers may be blocked), stops if refused, and can be resumed. Saves to the database (`source = kalimati_history`) and to `5_data_and_sources/kalimati/kalimati_prices.csv` + `fetch_log.csv`. Started for 365 days on 25 Nov 2026 at 11:28 (about 3 hours). | Unit tests (4). Dry run for 2 days, then the real run: 31 days saved by 11:42 with no errors; the price dashboard then showed real prices for all 5 crops, not stale. Check `logs/kalimati_backfill.log` for the finished count. |
| Today's prices kept up to date (Kalimati price agent, Proposed item 16) | Implemented | The agent (`1_backend_server/app/kalimati/agent.py`) runs inside the backend when `PRICE_AGENT=true` (set by `start_krishak.sh` and `phone_test.sh`; default off so tests never go online). It checks Kalimati hourly in the morning until today's list is in, then every 6 hours. | **Tested 7 Dec 2026:** 52 agent tests pass; a dry run read 117 prices from the live bulletin; the running backend saved the new list (2083-08-21, 117 prices) at 16:58 Nepal time, and `--status` shows "ok". Fixed the same day: two copies of the agent could crash with a duplicate-key error (now one atomic save), and a backend that had lost its Atlas connection was restarted. Full backend tests: 444 pass. Still Proposed: supervisor approval; Kalimati's permission not yet confirmed. |
| Green beans linked | Implemented (decision to confirm with supervisor) | Green beans = घिउ सिमी (लोकल) and घिउ सिमी (हाइब्रीड); not राजमा or टाटे सिमी. Also fixed: स्थानीय काउली(ज्यापु) was not counted as cauliflower. Older rows re-linked. | Parser tests (17 passed); dashboard shows green beans. |
| Demo prices removed | Done | `seed_demo_prices --remove`: 129 invented rows deleted, real prices untouched. | Dashboard: `includes_demo_data: false`. |
| Input requests (ordering from input shops) | Implemented, Proposed item 12 | Backend: `app/input_order_rules.py`, `input_order_schemas.py`, `routers/input_orders.py`; farmer's bell gets the admin's changes; activity-log labels. Flutter: Guide → Input shops → Request inputs; My input requests; admin More → Input requests. Streamlit: the same three places (`views_inputs.py`). Texts in `3_web_app_streamlit/i18n_inputs.py` (Nepali first draft). | Backend 242 unit tests; **smoke test 152 passed** (14 new input-request checks) against a second backend on port 8001 with Atlas, test data deleted. Flutter widget test; checked in the app's browser at phone size with a test farmer and test admin (deleted afterwards). Streamlit: stand-in screen tests only (149 passed), not seen in a browser. |
| "Keep me logged in" in secure storage | Implemented | Flutter: Android Keystore / iOS Keychain via `flutter_secure_storage`, moved once from the old place; web unchanged. | Unit test; Android debug build OK. iOS build not possible on this Mac yet (Xcode is missing the iOS 26.5 platform). |
| Guide and admin More menus | Implemented | Shown as coloured tiles like the home screens (Flutter). | Browser at phone size (admin More). |
| Streamlit clean-up | Implemented | `use_container_width` (deprecated) replaced by `width="stretch"` (the map widget keeps its own option). | Streamlit tests 149 passed. |

Still needs the student (cannot be built here): Gmail app password for real email (`cd 1_backend_server && .venv/bin/python -m app.scripts.set_email`; done 2 Dec 2026), an SMS account, a server with HTTPS for a release app, the iOS 26.5 platform in Xcode, supervisor approval of items 1–12, a Nepali speaker, verified crop-guide numbers, training the tea/coffee scan model in Colab.

## 25 Nov 2026 (afternoon/evening): Guide by zone with data from the Koshi Province Agriculture Diary 2083

Asked by the student: crop guide, calculator, input shops, input requests and crop reports should be the main, attractive part, with advice
by altitude and region; download the Krishi Diary and build everything at once. **Implemented** in the backend, Flutter and Streamlit. PROPOSED (supervisor item 5 extended).

| Part | What | Tested |
|---|---|---|
| Source | Koshi Province Agriculture Diary 2083 (official PDF from doad.koshi.gov.np, kept in `5_data_and_sources/sources/`). 39 rows for the 5 crops copied with printed page numbers into `5_data_and_sources/guidance/koshi_krishi_diary_2083_vegetables.csv`; 11 rows have a check note (merged or unclear cells). See `5_data_and_sources/guidance/README.md`. | Every row reads without errors and every printed planting time is understood as months (unit tests). **Not yet checked by a person against the book.** |
| Drafts | `app.scripts.load_guidance` loaded the 39 rows as unpublished drafts. Farmers see nothing until an admin checks and publishes. | Checked in the database: 39 rows, 0 published. |
| Zones | My farm: district, map location (tap on OpenStreetMap), height (free Open-Meteo service, location rounded to ~1 km; or typed), or the farmer's own choice. Terai/besi < 800 m, mid-hills 800–1800 m, high hills above (diary p. 101; settings; to confirm). | Smoke test: a farm at 26.91, 87.93 got 1232 m → mid-hills. Unit tests for the zone order (choice > height > district). |
| Guide screens | Banner "Advice for: Mid-hills · about 1232 m", plant now / coming up this month, crop list with counts, crop page with each variety group: planting time as printed + 12-month strip, spacing, seed, compost/urea/DAP/MoP per ropani, source and page, check note. | Flutter and Streamlit in a browser at phone size with a test farmer and 4 published "UI TEST" copies of book rows (deleted afterwards): Mangsir → potato कुफ्रिसिन्दूरी (mid-hills कार्तिक–पुस) shown under "plant now", as in the book. |
| Calculator | Area in ropani, aana, bigha, kattha, dhur or hectare → amounts from the book's per-ropani figures (server-side). "Request these from a shop" fills an input request. | 3 ropani of रोमा: compost 4500–6000 kg, urea 24, DAP 21, MoP 15, seed 21–30 g (browser, both apps); unit tests; Flutter widget test through to the filled request form. |
| Crop reports | Optional photo (one per report, visible to the farmer and admins only); zone and height saved with the report; admin ready answers. Scan result → crop guide / ask an expert. | Smoke test (photo, 409 on a second photo, admin sees it, buyer gets 404, zone saved). Flutter widget tests; Streamlit stand-in tests. |
| Admin | Book table with Checked/Published switches, "Publish all checked", CSV import (all or nothing, errors by line); input-shop CSV import; all logged. | Smoke test (import, draft hidden, publish, amounts, shop import). Browser: Streamlit book table. Bug found and fixed: opening the Streamlit table unpublished rows that were published but not checked; now it saves only when a switch is flipped (new test). |

Tests on 25 Nov 2026: backend **252 passed**, Streamlit **153 passed**, Flutter **36 passed** (`flutter analyze` clean), smoke test **168 passed** (against a second backend on port 8001; test data deleted).

## 25 Nov 2026 (night): maps for farmers and buyers, place picker with "My location", admin "check and publish all"

Asked for by the student: the farm map was not responsive and had no current location; buyers and farmers should see shops on a map.
All **Proposed** (item 13 on the supervisor list), **Implemented**.

| Part | What | Tested |
|---|---|---|
| Place picker | Full-screen map (any screen size) to choose a place: search a place name (OpenStreetMap Nominatim through `/api/places/search`, cached, 1 call a second), **My location** (GPS; asks permission), + / − zoom, tap to drop the pin, "Use this place". Used in My farm, My shop, new harvest, and the two "near me" searches (the typed latitude/longitude boxes are now behind "Type the numbers instead"). A new harvest starts at the farm's saved place. | Flutter widget test (search → choose → My location refused / found → save farm). Browser at phone size with a test farmer: searched "Fikkal" → Fikkal, Suryodaya, Ilam; saved → Mid-hills. **My location not tried on a real phone.** In a phone browser it works only on https or localhost, so on the Wi-Fi test link (plain http) the app explains this instead; the installed Android app asks for permission (manifest and iOS reason text added). |
| Map screen | Home → Map (and a map card on both home screens; admin More → Map). Farmer: my farm, my harvests, buyer shops (about 1 km off, no phone), input shops (phone, Call, Request inputs). Buyer: my shop and harvests for sale (about 1 km off unless shared exactly), Order this. Layer switches with counts, distance 10/30/60/100 km, search around here, near my current location, back to my place, nearest-first list (pull-up sheet on phones, beside the map on wide screens), "Directions in Google Maps" (opens Google Maps; no Google key). Backend `GET /api/map`. | Backend unit tests (4), smoke test (10 new checks: farmer sees the buyer shop without phone, buyer sees the harvest but no other buyers, outside Nepal refused, place search answered). Flutter widget tests (farmer and buyer). Browser with a test farmer and buyer (deleted afterwards): phone size and wide screen. Fixed during the check: layer chips were dark text on dark green; "search around here" covered the zoom buttons; the list was not strictly nearest first; a long title was cut off; a tap on the list title now opens/closes it (dragging is not possible with a mouse). |
| Admin "Check and publish all" | Book table: one button that publishes every unpublished row, only after the admin ticks "I compared the rows with the book". Backend `POST /api/admin/practices/publish-all` refuses without the tick; logged. Flutter and Streamlit. | Backend unit test; smoke test (refused without the tick, farmer 403, nothing changed); Flutter widget test. **Not pressed for the real 39 rows**: that is the admin's job after checking them. Streamlit by stand-in tests only. |
| Input-shop directory | `app.scripts.osm_input_shops` searched OpenStreetMap for agrovets in Ilam–Jhapa: only **1** usable shop (Gopal Nursery, Jhapa, no phone) in `5_data_and_sources/input_shops/osm_candidates.csv`; a meat shop was wrongly matched and is now filtered out. The directory needs the Agriculture Knowledge Centre's list of input dealers (`5_data_and_sources/input_shops/README.md`). | Script run on 25 Nov 2026 (Overpass busy at first; it waited and retried). Nothing imported. |
| Phone test script | `phone_test.sh start` now rebuilds the web app whenever the app code changed (before, only the first time, so phones could get old screens). | Used on 25 Nov 2026. |

Not done: a map screen in the Streamlit app (the Streamlit app keeps its existing Folium maps). (Satellite view was added later, 25-26 Nov 2026, see below.)

Tests on 25 Nov 2026 (night): backend **256 passed**, Streamlit **153 passed**, Flutter **40 passed** (`flutter analyze` clean), smoke test **177 passed, 0 failed** (against the phone-test backend on port 8000; test data deleted), web release build OK.

## 2 Dec 2026: tomato first

The student decided to finish **tomato** properly before the other approved crops: diseases, why they happen, what they
harm, how to treat them, medicines, what to avoid, for Ilam and Jhapa, and the crop guide. **Proposed** (item 15 on the
supervisor list). First as data files; later the same day also in the backend and the Flutter app (table at the end of
this section).

| Part | What | Status |
|---|---|---|
| Book rows | `5_data_and_sources/tomato/`: 8 tomato diseases and pests, 11 medicine options with doses as printed, 5 other facts (soil pH, storage, "chemicals last", "choose blue or green label"); every row has its printed page; page pictures in `check_pages/` | copied by hand from the page pictures and compared twice; the admin still has to check them against the book |
| Medicine check | All 12 active ingredients are on PQPMC's registered list 2081 and none is banned. Bt: the book says 1% WP, the list has only 0.5% WP (flagged). Four are WHO class II (moderately hazardous) | done, 2 Dec 2026 |
| Not in the book (left empty) | fertilizer against a disease, separate disease advice for Ilam and Jhapa (the table is province-wide), waiting time before harvest, Septoria, leaf mould, bacterial spot | needs a second verified source |
| Tomato leaf photos | eight sets in `5_data_and_sources/tomato/scan_datasets/` (PlantVillage, PlantDoc, Tuta, Pakistan 830 real photos, Netrokona, three Bangladesh sets); all checked against published hashes; artificial copies never used | **Tested**: tomato-only model trained and installed 3 Dec 2026 (see "Tomato-only scan model" below) |

- **Limitation notice on the Scan screen (8 Dec 2026)**: a notice above the photo buttons says the project is by one student developer, covers tomato only, and that the scanner gives a tomato answer for any plant. Implemented (`lib/features/guide/guide_screens.dart`, texts `scan_limit` and `scan_limit_title` in `tool/texts/i18n_extra.py`). Tested: `flutter analyze` clean and `flutter test` 102 passed (8 Dec 2026). **Checked by hand in a browser on 8 Dec 2026** (Claude's built-in browser, web app from start_krishak.sh, the student's farmer account, real backend and database, English, about 800 px wide): Guide → Scan the crop shows the amber "Limit of this scanner" notice under the subtitle and above the crop picker; the crop picker lists only Tomato (no "I do not know", no other crops); no console errors. No photo was scanned in this check. Not yet seen: the Nepali screen, a real phone. The Nepali text is a first draft and needs a Nepali speaker.
- **Scan crop choice is Tomato only (8 Dec 2026, student's decision)**: the Scan screen no longer offers other crops or "I do not know" (which used the all-crops model); if the server has no tomato model the screen says scanning is not ready. Implemented in the app and (same day) in the backend: `SCAN_CROPS = ["tomato"]` and `scan_crop()` in `app/scan_engine.py`; `POST /api/scan` checks a photo without a crop as tomato and refuses any other crop with 422 "Only tomato can be scanned"; `/api/scan/status` offers only tomato, and says not ready (`no_supported_crop`) if no installed model knows tomato. Backend tested by unit tests only: 446 passed (8 Dec 2026), including 2 new ones. Smoke test against Atlas on 8 Dec 2026 (after the student fixed Atlas Network Access): **310 passed, 0 failed**, including the 3 new tomato-only checks (no crop answers as tomato; status offers tomato only; potato refused with 422); temporary test data deleted. Tested: `flutter analyze` clean; 2 scan widget tests pass with a pretend backend that reports brinjal and beans too (only Tomato is offered; the limitation notice shows).

- **Tomato scan on 10 new web photos (8 Dec 2026)**: 10 openly licensed tomato leaf photos from Wikimedia Commons (early blight 1, late blight 2, Septoria 3, leaf mould 3, target spot 1), each checked against all 19 415 training/test photos (BioCLIP similarity under 0.90 and no matching hash; one first pick was a PlantDoc copy and was replaced), then run through the server's own scan code with the installed tomato model, prepared like the app. **Tested** (on this Mac, not over the network): right top guess **4 of 10**, real disease in the top 3: 8 of 10; "fairly sure" 5 times, **wrong 3 of them** (all three said Septoria, which has no book page, so no wrong medicine was shown). Too few photos to measure accuracy; in line with the 43 % from the larger test. Details, sources and licences: `5_data_and_sources/tomato/scan_test_web/test_10_photos_2026-12-08/README.md`.

- **"Fairly sure" only for proven diseases (8 Dec 2026)**: on 7 301 held-out field photos (leave-one-set-out scores, `loso_v3`) the model named Septoria 402 times for 233 real Septoria photos, and "fairly sure" answers were right only 31 % (early blight), 40 % (bacterial spot), 58 % (Septoria). Now only labels in the model's `sure_labels` list (healthy, late blight, yellow leaf curl virus: right 75 %+ when sure) may be "likely"; others at 60 %+ are "unsure". Implemented in `app/scan_engine.py` and the tomato model's labels file; analysis script `4_leaf_scan_model/sure_labels_check.py`. Tested: 449 backend unit tests pass (3 new); smoke test 310 passed, 0 failed (server restarted with the change, 8 Dec 2026); 10 web photos: "fairly sure" once (right) instead of 5 times with 3 wrong. Measured honestly, "fairly sure" answers right 70 % → 79 %. **The model's guesses are unchanged** (still Septoria first too often); fixing that needs retraining with more field photos. Plan: `4_leaf_scan_model/IMPROVEMENT_PLAN_2026-12-08.md`. Not checked in a browser.
- **New tomato scan model, DINOv2 (9 Dec 2026, night; leaf scan is Proposed)**: retrained on 30,843 photos (`tomato_work_v7`: three more open sets, Ghana, Pirojpur, TLID, Maharashtra, PlantCity; copy-checked) with a stronger picture network (DINOv2 ViT-S/14, Apache 2.0). **Implemented, Tested, installed** in `1_backend_server/models/` (SHA-256 `b8d956b091a6…`, 87 MB, 224 px). Leave-one-set-out on **8 places**: **51 % right on a new place** (36–63 % per place); on the 5 places the 3 Dec model was measured on: 52.8 % (3 Dec model 43.6 %). Online test of **85** openly licensed web photos (iNaturalist, Wikimedia; leaf check by eye and copy check first): **40 of 85 right (47 %)**, truth in the top 3 for 62 (73 %); the 3 Dec model: 35 (41 %) and 50 (59 %). `sure_labels` now healthy and yellow leaf curl only (late blight was right only 55 % when sure); honestly measured, "fairly sure" on 19 % of photos and right 90 % of those times. On held-back photos from the same places it trained on: 83 % (easier test, not the number to quote). **The student's goal of 80 % on new places was not reached.** Tested: backend unit tests 449 passed; server restarted with `start_krishak.sh`; smoke test against Atlas **310 passed, 0 failed** (9 Dec 2026, all 10 scan checks). Not checked in a browser or on a phone. Undo: copy the two files from `4_leaf_scan_model/installed_backup_2026-12-09_before_dinov2/` back. Also tried (9 Dec 2026, 02:00–07:06): a 4× larger network (DINOv2 ViT-B) and the two averaged; on 6 new places the averaged pair got 51.0 % vs 49.5 % and was worse on Ghana, online 44 of 85; **Tested, not installed** (too small a gain for 4× the time and 5× the size). Details: `4_leaf_scan_model/IMPROVEMENT_PLAN_2026-12-08.md` section 7, test photos: `5_data_and_sources/tomato/scan_test_web/test_100_photos_2026-12-08/README.md`.
- **Online test of 20 tomato problems of Koshi Province (9 Dec 2026; leaf scan is Proposed)**: problems from the Koshi Province agriculture diary 2083 (printed p. 210–217) and Nepal studies; openly licensed iNaturalist and Wikimedia photos, leaf check by eye and copy check before scoring. Usable photos for only **15 of the 20** (59 photos; none for early blight, bacterial spot, bacterial speck, Fusarium wilt, leaf curl). **Tested** with the installed model through the app's own photo path: on the 6 problems it knows, **12 of 25 right (48 %)**, right answer in the top 3 for 17; Tuta leaf miner 0 of 4 (blotch mines not learned). On the 9 problems it does not know (34 photos: wilt, root-knot, insects, powdery mildew, ...) it names one of its own diseases (Septoria 13 times) but never said "fairly sure" (17 unsure, 17 not sure). Details: `5_data_and_sources/tomato/scan_test_web/test_ilam_jhapa_20_problems_2026-12-09/README.md`.
- **Retrained with Tanzania Tuta absoluta photos (9 Dec 2026; leaf scan is Proposed)**: open set Rubanga et al. 2020 (Zenodo 4305416, CC BY 4.0; 2,005 Tuta + 892 healthy net-house photos) added to the training data (`tomato_work_v8`). **Tested, not installed**: Tuta photos from other places were not recognised better (iNaturalist 3 of 15 both; Nigeria test farm 35 → 32 of 53); 3 new places 58.9 % → 58.7 %; 85 online photos 40 → 44. The installed model is unchanged, so no backend re-test was needed. Details: `4_leaf_scan_model/IMPROVEMENT_PLAN_2026-12-08.md` section 9.

### In the app (2 Dec 2026, evening)

| Part | What | Tested |
|---|---|---|
| Backend | `app/problem_rules.py` (reads the two CSVs all or nothing; WHO hazard and registration helpers; Bt "held"), `app/scripts/load_crop_problems.py` (drafts; `--update` replaces changed rows and makes them drafts again), `app/routers/crop_problems.py` (5 endpoints, see API.md), collection `crop_problems`; every admin load/publish/hide is in the activity log; scan guesses carry `book_key` | 8 unit tests with the fake database (real CSV files, Bt held, hazard helpers, publish needs Checked, scan mapping, bad files load nothing, load/check/publish/hide, changed row). Backend total 295 passed. Smoke test against Atlas on 2 Dec 2026: **196 passed, 0 failed**, including 9 tomato checks (farmer cannot load or publish, admin sees all 8, farmer sees only published and never a held medicine, buyer can read, unchecked publish 422, unpublished 404). The 8 rows stay in the database as unpublished drafts |
| Flutter | Crop page → "Diseases and pests (book)" → list → one item: symptoms, why, what it harms, care, bio options, medicines as choices (dose exactly as printed, the numbers, WHO hazard chip, registered with list page), safety, "same for Ilam and Jhapa", what the book does not say, not a diagnosis, source and page. Admin: More → Crop guidance → Diseases (book): load the book rows, Checked and Published switches, held medicines with the reason (`lib/features/guide/problem_screens.dart`). Scan result: "What the book says" or "The book has no advice for this one" | 3 widget tests with a pretend backend (farmer list and detail with the real T8 row, Bt not shown; unpublished item refused; admin load, needs Checked first, then publish). Flutter total 46 passed, analyze clean. Browser check on 2 Dec 2026 (web app from start_krishak.sh, 800 px wide, student's admin account, real database): Diseases (book) tab lists the 8 rows (0 checked, 0 published) with pages and medicine counts, the held Bt dose in red with its reason; T8 page shows symptoms, cause, harm, care, 3 medicine choices with doses as printed, hazard and registration labels, safety and not-a-diagnosis notes; the reader list correctly says nothing is published yet; no console errors. Nothing was switched on. Not yet seen: a farmer or buyer account, the Nepali screens, a real phone. The scan → book link has no test yet |
| Streamlit | not built: the Streamlit app was removed the same day | — |

### Leaf scan with 3 field photos from the web (2 Dec 2026, night)

3 openly licensed tomato photos from Wikimedia Commons (early blight, late blight, mosaic; sources, licences and hashes in
`5_data_and_sources/tomato/scan_test_web/README.md`) run through the server's scan model (`app/scan_engine.py`, called
directly; no account, not through the app screen). **Right top guess: 0 of 3 with the crop not given (the scan screen's
default; all three top guesses were another crop), 1 of 3 with crop = tomato (early blight at 34 %).** None reached
"likely", so the app would not claim to be sure, but for the late-blight photo the top guess (mosaic, 52 %, "unsure")
would open the wrong page of the book. **Tested, failed on field photos**: the 0.965 accuracy holds for lab-style
photos only.

### Tomato-only scan model (2–3 Dec 2026)

Tomato-only model (installed 3 Dec 2026, second version, **Implemented, Tested, installed**): EfficientNet-B0 trained on this Mac on lab and field photos (PlantVillage, PlantDoc, Pakistan, Netrokona, Tuta, and two more Bangladesh sets: Rachin & Likhon, Hossain et al.), 11 labels including **leaf miner** (now from three places). Used when the farmer picks Tomato. Leave-one-set-out on **five** places (a whole photo set never trained on): **43 % right on a new place** (the 2 Dec model on the same five places: 36 %; the all-crops model 20–24 %); when it says "likely" it opens the wrong book page on 2.5 % of photos (2 Dec model 5.0 %). In a new place it finds only 26–56 % of leaf-miner leaves and calls some other diseased leaves "leaf miner". Healthy-or-not on 941 Bangladesh photos never trained on: 96 % (old 61 %). Leaving leaf miner out scored 46 % but was confidently wrong more often (5.7 %), so it was not installed. Details: `4_leaf_scan_model/README.md`.
- Server: `app/scan_engine.py` loads `models/tomato_scan.onnx` (SHA-256 `8db8d127dd97…`) for crop = tomato and falls
  back to the all-crops model if it is missing; the answer says which `model` answered. 7 new unit tests (backend
  **330 passed**, 3 Dec 2026); smoke test **197 passed, 0 failed** (3 Dec 2026, after installing the second tomato model), including "crop = tomato uses the
  tomato-only model" and "another crop uses the all-crops model".
- Tested through the server's code (`4_leaf_scan_model/evaluate_tomato_scan.py`, test split, 3 Dec 2026): field photos
  89 % right on the photos both models know (old 27 %); confident wrong book links 1 % of photos (old 5 %). These
  photos come from the same sets as the training photos, so **43 % (leave-one-set-out) is the honest number**.
- 3 Wikimedia photos: late blight right ("likely", 72 %), early blight "cannot tell", mosaic called Septoria (41 %).
- **Not yet done**: a scan in the browser or on a phone with a farmer account; a real leaf from Ilam or Jhapa.

## 2 Dec 2026: real email codes (to the user's own inbox instead of the backend log)

Asked by the student: send the one-time codes (sign-up, every login, forgot password, change number, add email) to the
user's real mailbox. Part of **Proposed** item 2. Code **Implemented**; real sending **Tested on 2 Dec 2026** (see the evening note below).

| Part | What | Tested |
|---|---|---|
| Email content | `app/notify.py` `code_email`: subject "Krishak Sathi code / कृषक साथी कोड" (the code is not in the subject, so it does not show on a locked phone); English then Nepali; what the code is for, 10 minutes, use once, never share it, "ignore this if you did not ask"; HTML layout plus a plain-text copy. Nepali is a first draft: needs a Nepali speaker. | Unit tests (both languages, every purpose has text). |
| Sender and headers | Inbox shows **"Krishak Sathi"** as the sender (`SMTP_FROM_NAME`, new optional setting, default "Krishak Sathi"; line added to `.env.example`). Date, Message-ID and "Auto-Submitted" headers added (fewer emails in Spam, no auto-replies). | Unit tests with a pretend mail server. |
| Safe connection | TLS with the mail server's certificate **checked** (before, `starttls()` without a context did not check it). Port 587 (Gmail) uses STARTTLS; port 465 uses TLS from the start. | Unit tests; real connection to smtp.gmail.com:587 from this Mac on 2 Dec 2026: TLS 1.3 with a checked certificate (no login, no email sent). |
| Clear failures | Log line says why sending failed (wrong app password, address refused, server not reachable, timeout, certificate) with the address masked (`r***@gmail.com`); never the code or the password. A refused address tells the user "check it" (400); other failures "try again later" (503). Each sent email logs "Email code sent to r***@… [purpose]" (no code). | Unit tests. |
| Failed send does not count | `routers/otp.py` `issue_code`: if the email could not be sent, the new code is removed, so the person can ask again at once (no 60-second wait, not counted in the 5-per-hour limit) and an earlier code that did arrive keeps working. Older codes are cancelled only after the new one was sent. | Unit tests (fake database). |
| Set-up script | `app.scripts.set_email` now sends its test email through the same code the app uses (sender name, checked TLS, English + Nepali sample with code 000000), so a test that arrives proves the app's emails work. Nothing is saved unless the test email went out. | Not run (needs the app password). |

Tests on 2 Dec 2026: backend **311 passed** (16 new email tests + 2 new code-request tests). Smoke test first refused by Atlas;
after the student allowed this Mac's IP (103.191.131.185) in Atlas → Network Access, `check_db` handshake OK and the
**smoke test 196 passed, 0 failed** against a second backend with the new code on port 8001 (sign-up, login, forgot-password,
change-number and add-email codes all work end to end; the smoke test uses `@example.test` addresses, which are never emailed,
so this does NOT prove real sending). Temporary test data deleted. Streamlit tests not run (the Streamlit app was removed on 2 Dec 2026).

Later on 2 Dec 2026: `set_email --dialog` added (Mac pop-up windows instead of Terminal questions; 6 unit tests). The student chose to **skip the Gmail set-up for now**, so real email stays **Pending** and codes keep going to `logs/backend.log`.

**Later on 2 Dec 2026 (evening): Gmail set up and first real email sent.** The student turned on Google 2-Step Verification, made an app password and saved it with `set_email --dialog` (the set-up's own test email was sent; a fix was needed first: a copy from Google's box can carry non-breaking spaces, which the check now removes; 8 set-up tests). App restarted with `start_krishak.sh`. A forgot-password code requested through the running app (`POST /api/auth/otp/request`) gave HTTP 200 and `logs/backend.log` says "Email code sent to a***@gmail.com [reset]" (no DEV MODE line): **Gmail accepted the email**. **The student confirmed the code email arrived in the Gmail inbox: real email Tested, 2 Dec 2026.** Sign-up, login, add-email and change-number codes go through the same `send_code` → `_send_email` path but were not yet tried by hand with a real inbox.

Still to do, in this order: (1) done 2 Dec 2026 (Atlas IP allowed); (2) done 2 Dec 2026; (3) done 2 Dec 2026; (4) by hand with a real inbox: sign-up, login code, forgot password, add email, change number, in the Flutter
web app; check Spam; check `logs/backend.log` says "Email code sent" and no longer "DEV MODE"; (5) done 2 Dec 2026: real email marked
**Tested** here and in `SUPERVISOR_APPROVAL_LIST.md` item 2 (forgot-password code to a real inbox).

## 3 Dec 2026: login with the password only (no emailed code at every login)

Asked by the student: the code should be needed when creating an account, but a normal login with the right password should
not ask for a code, because it annoys users. Backend `routers/auth.py` `_login`: the emailed login code is asked only when the
new setting `LOGIN_EMAIL_CODE` is true (`app/config.py` `login_email_code`, default **false**; line in `.env.example`). Codes are
still needed at sign-up, forgot password, change number and add email. Wrong passwords are still limited (5 per 15 minutes),
"keep me logged in" still works, and the `/docs` Authorize button now works for every account. The Flutter app needed no change:
it shows the code step only when the server asks for it. **Implemented**.

Tested 3 Dec 2026: backend unit tests **330 passed** (new `tests/test_login_code_setting.py`: setting off by default, right
password logs in with no code made or emailed, wrong password 401, code step comes back with the setting on). App restarted;
**smoke test 197 passed, 0 failed** against the running app on :8000 with Atlas (password alone logs in, no login code emailed,
remember me, docs-page login, wrong password 401; the first run failed only because the test's own login helper did not pass
"remember me" on the first call, fixed). Not yet tried by hand in the browser with a real account.

## 2 Dec 2026: sign-up in two pages (details, then the code)

Asked by the student: after entering the details and pressing continue, the code should come on its own page, not in the same
place. Flutter `RegisterScreen` (`lib/features/auth/register_forgot.dart`): page 1 has only the details and a **Continue** button
(was "Send code"); page 2 "Check your email" has only the code, Verify, Send a new code, Back. The back arrow and the phone's back
button on page 2 now return to page 1 with the details kept (before, the arrow left sign-up and everything typed was lost).
A missing name, phone or email now says so (`sec_fill_all`) instead of showing the password hint. New texts `sec_continue`,
`sec_fill_all` (English + Nepali first draft). **Implemented**.

Tested 2 Dec 2026: `flutter analyze` clean, Flutter tests **48 passed** (sign-up test now checks: no code box on page 1, Continue →
page 2 with the code and no detail boxes, back arrow → details kept; new test: missing details → message, no code requested).
By hand in the app's browser at phone size against the real backend: details → Continue → "Check your email" page with only the
code → back arrow → details still filled in (made-up `@example.test` address: never emailed, no account created).

## 2 Dec 2026: forgot password in separate steps

Asked by the student: do not show the code box and the new password together; the new password should appear only after the
code is verified. Flutter `ForgotScreen` (`lib/features/auth/register_forgot.dart`) now has three steps: (1) phone or email →
Send code; (2) only the 6-digit code with **Verify and continue** (calls `/api/auth/otp/verify`, keeps the one-time proof);
(3) only after the code was accepted: a green note, new password, repeat, **Change password**, and **Start again**. Two new texts
`sec_code_ok_new_password`, `sec_start_again` (English + Nepali first draft). No backend change. **Implemented**.

Tested 2 Dec 2026: `flutter analyze` clean, Flutter tests **47 passed** (new widget test: no password boxes on step 2, a wrong code
stays on step 2, the right code opens step 3, a 5-character password is refused before anything is sent, then the reset is sent).
By hand in the app's browser at phone size (375 × 812) against the real backend on :8000: step 1 → step 2 shows only the code and
Verify, a wrong code shows "The code is wrong or has expired." and no password boxes (a made-up `@example.test` address, so no
email was sent). Step 3 with a real emailed code **not yet tried by hand**.

## 2 Dec 2026: shorter passwords (6 characters or more)

Asked by the student: farmers and buyers may choose a password of **6 or more characters** (was 8). **Implemented**.

| Part | What | Tested |
|---|---|---|
| Backend | One shared rule `PASSWORD_MIN_LENGTH = 6` in `app/security.py`, used by sign-up (`auth_schemas.RegisterIn`) and forgot password (`otp_schemas.PasswordResetIn`). Admin accounts made with `app.scripts.create_admin` still need 8 (not changed on purpose). Passwords that already exist keep working. | Backend unit tests **312 passed** (new test: 6 characters accepted, 5 refused, for sign-up and reset). |
| Flutter app | Sign-up screen checks 6. Forgot-password screen now checks 6 **before** it uses the emailed code (before, a too-short new password spent the code and the person needed a new one). Hint text "At least 6 characters" / "कम्तीमा ६ अक्षर" (in `tool/texts/i18n.py`, copied by `export_strings.py`; Nepali first draft). | `flutter analyze` clean, Flutter tests **46 passed**. Not yet tried by hand in a browser. |

## 27 Nov 2026 (evening): folders renamed for the defence, defence guide written

Folders renamed so they are easy to point at: `backend` → `1_backend_server`, `flutter_app` → `2_mobile_app_flutter`,
`frontend` → `3_web_app_streamlit`, `ml` → `4_leaf_scan_model`, `data` → `5_data_and_sources`, `docs` → `6_documents`
(the dataset spreadsheet from `Claude outputs` moved into `6_documents`). Every path in code, scripts, settings and
documents was updated (266 changes). New: `DEFENCE_GUIDE.md` (folder map, how every part works, sources, tests, demo plan).

Tested after the rename: backend **287 passed**, Streamlit **177 passed**, Flutter analyze clean and **43 passed**,
`start_krishak.sh` (server + web app answer), `phone_test.sh start` (https link answers), smoke test **187 passed, 0 failed**.

## 27 Nov 2026: full check of the whole project

| Check | Result |
|---|---|
| Backend unit tests | **287 passed** |
| Streamlit stand-in tests | **177 passed** |
| Flutter `analyze` / tests | clean / **43 passed** |
| End-to-end smoke test (real server and Atlas) | **187 passed, 0 failed** (2 new checks) |
| Walk through every farmer screen (home, sell, new harvest, orders, guide, crop list, crop page, calculator, input shops, my input requests, report, my reports, scan, map, nearby shops, prices, updates, profile, my farms) in the app's browser with a test farmer | every server call answered OK; the only "not found" is the admin's free-text crop note, which is not written yet (shown as "not published", by design) |
| Same for every buyer screen (home, browse, orders, pay, map, crop guide, crop page, calculator, input shops, prices, profile) with a test buyer | every call OK. Test accounts deleted afterwards |
| Admin screens | automated tests only: making a test admin directly in the database was refused by the safety check (admins are made only by the student with `app.scripts.create_admin`) |

Defects found and fixed:
1. **"Rate this buyer" came back after logging in again** (the app only remembered the rating until logout, then the server said "already rated"). Orders now carry `rated_by_me` from the server; both apps use it. Smoke test checks it.
2. **"Nothing confirmed yet" next to "Rs 0"** on the farmer home. With nothing to receive it now says "Nothing waiting: every order is paid or not started yet." (both apps; Nepali draft).
3. **Nearby shops started at a fixed point in Ilam bazaar**, not at the farmer's farm. It now starts at the main farm's place.
4. Two out-of-date lines in this file (satellite view "not done", "My location" "still to try") corrected.

Still open (need the student, a person or hardware; not code): publish the 39 checked book rows; phone numbers and places for the
41 input shops; Nepali text review; a real-phone pass of every screen; iOS build (Xcode iOS platform missing); a signed release
build and an online server with real HTTPS; Gmail app password for real emails (done 2 Dec 2026); Kalimati permission email; supervisor approval
of the Proposed items.

## 26 Nov 2026 (afternoon): help for the admin to fill the crop guide and the input-shop directory

- **Book-checking page** `5_data_and_sources/guidance/check_book_rows.html`: the 9 book pages (printed 160–175) as pictures, each with
  the rows copied from it and a ✓ box per row (39 rows; potato column-order warning). Made from the same CSV the drafts
  were loaded from. Checked: all 39 rows and 9 pictures are in the file. The admin still compares and publishes.
- **Agrovet candidates** `5_data_and_sources/input_shops/candidates_ilam_jhapa.csv`: 41 shops (4 Ilam, 37 Jhapa) from eSewa's public
  Koshi Province merchant list, chosen by name; no phones or map places in the source. All 41 pass the import rules.
  The admin confirms them by phone before importing. The Agriculture Knowledge Centre websites have no dealer list.
- **Imported the same day at the student's request** (before phone checks): 41 shops now in the directory, active,
  logged in admin_activity under the admin. No phones yet; products marked "confirm by phone". Only Gopal Nursery has a map place.

## 26 Nov 2026 (afternoon): crop guide and input shops for buyers and admins too

**Proposed**, **Implemented**. Before, only farmers could open them.
- Buyers: Home → "Choose crop guide" and "Farm input shops" (Flutter tiles, Streamlit buttons); crop page and calculator.
- Admins: More → the same two screens, showing exactly what farmers see (next to the book table and the shop directory they manage).
- Read only for them: requesting inputs from a shop, "request these from a shop" in the calculator, and reporting a crop
  problem stay farmer-only (the server already refuses them for other roles).
- The server already let any logged-in person read published guide rows and active input shops; no backend change.

Tested: Flutter test (buyer opens the guide, a crop page and the shop list with no request button; admin sees both in More),
Flutter **43 passed**; Streamlit stand-in tests **177 passed**. Content still depends on the admin: the 39 book rows are not
yet published and the input-shop directory is still empty.

## 26 Nov 2026 (later): several farms per farmer, remove a farm's place, phones kept an old app copy

All **Proposed**, **Implemented**.

| Part | What | Tested |
|---|---|---|
| Several farms | `app/farm_rules.py`; `GET/POST /api/me/farms`, `PUT/DELETE /api/me/farms/{id}`, `POST /api/me/farms/{id}/main`. Each farm has a name, district (Ilam/Jhapa), optional place, height and zone; at most 10. One is the **main farm**: the Guide's advice, crop reports and the map start from it (a copy stays in `users.farm`, so `/api/me/farm` and older code keep working). A farm saved before today becomes "My farm". Deleting the main farm makes the next one main. Flutter: Guide → My farms lists the farms (Main farm badge, Use for the Guide's advice, Edit, Delete with a question first, Add a farm); the farm form has a name and **Remove the place**; the Guide banner says which farm the advice is for; other farms show on the Map. Streamlit still edits only the main farm. | Backend tests (5), smoke test (6 new checks), Flutter test (add, make main, remove place, delete). Browser: an existing farmer's farm shown as "My farm", Main farm. |
| Phones kept an old app | The phone loaded the app once and then used its stored copy, so it still ran the old "My location" code. Both phone links now send `Cache-Control: no-cache`, so a browser checks for a newer version every time. | `curl` shows the header. |
| "My location" | Tries the quick Wi-Fi/tower position first (a position up to 10 minutes old is fine), then GPS; if both fail, the phone's own reason is shown in brackets under the message and noted in the server log (`POST /api/client-log`, no location sent). | Flutter tests. **Tested on the student's phone on 26 Nov 2026** over the https test link: "My location" worked; the server log shows the phone opened My farms and saved a farm, with no location failure reported. |

Tests: backend **287 passed**, Flutter **42 passed**, smoke test **185 passed, 0 failed**.

**Auto-update of the phone app (26 Nov 2026):** the phone had kept running an old copy in an open tab. `phone_test.sh` now stamps each build with a version (`version.txt`); the app checks it when it opens and when the tab comes back, and reloads itself when a newer version is on the server (`lib/app_update.dart`). Needed one manual reload to get it onto the phone the first time.

## 26 Nov 2026: phone still on the old link, sharper photos, Jhapa easier to find, map fixes

The student reported: "My location" still showed "only on the secure link", the map was unclear when zoomed in, "the map is
not responsive", and Jhapa was hard to find. All **Proposed** (item 14), **Implemented**.

| Part | What | Tested |
|---|---|---|
| Why location still failed | The phone (192.168.18.99) opened the **old http link** again (port 5050, `logs/web.log` 21:29); it never reached the https link. | Logs. |
| Old link sends phones to the secure link | `app/scripts/phone_link.py` now answers on port 5050: phones get a short page (English and Nepali) explaining the one-time "not private" warning, then the secure link opens by itself; other files on the old link redirect there too. The Mac itself (localhost) still gets the app over http. In the app, the "only on the secure link" message now has an **Open the secure link** button. | Backend tests (phone gets the page and the redirect, localhost gets the app); `curl` on the real servers. |
| Sharper photos | Esri **Clarity** (sharper; checked to cover 14 random points across both districts at zoom 9-17) up to zoom 17, Esri World Imagery only for the closest zoom (18 is the most detail Esri has here; zoom 19-20 are "no data"). On phone screens the photos are fetched one level deeper and drawn at the screen's real sharpness. Only one photo layer loads at a time, and the separate roads layer was dropped, so fewer downloads. | Compared one tile of each source over Ilam bazaar by eye (Clarity clearly sharper). Flutter tests. **Not yet seen on a phone.** |
| Map fixes | Picker now covers the whole screen (also the bottom menu); one "My location" button (with a spinner) instead of two; the home map card opens the Map when tapped (before, tapping it did nothing); district borders drawn as lines. | Flutter tests; code check clean. |
| Jhapa easy to find | **Ilam** and **Jhapa** buttons on the picker and the Map screen show the whole district (on the Map screen also loading what is in it); "ILAM" / "JHAPA" written across each district when zoomed out; with no place yet the picker shows both districts, or the district chosen in My farm. | Label points checked inside each district outline; Flutter tests. |

| Ilam / Jhapa buttons on the map | After the browser check the buttons were moved from the end of the sideways-scrolling row onto the map itself (top left, always visible); "ILAM" / "JHAPA" names moved off the bazaars so pins do not hide them; showing a district leaves room for the list at the bottom. | Flutter test (Jhapa button loads 60 km around Jhapa); browser. |

Tests on 26 Nov 2026: backend **282 passed**, Streamlit **153 passed**, Flutter **41 passed** (`flutter analyze` clean), smoke test **179 passed, 0 failed** (after the student allowed the new network 103.191.131.31 in Atlas), web release build OK.
Browser check at phone size with a test farmer and buyer (deleted afterwards): tapping the small home map opens the Map; the
Jhapa button shows all of Jhapa with its border and name and lists distances from Jhapa; the picker covers the whole screen
(no bottom menu) and starts on the farm; close-up photos near Ilam bazaar show single trees, roofs and paths sharply.
"My location" over https://(Mac):5443 was later **tested on the student's phone on 26 Nov 2026** (see below).

## 25 Nov 2026 (late night): "My location" fixed for phones, satellite view, Ilam and Jhapa only

The student reported "My location didn't work", asked for a satellite map, and asked to cover only Ilam and Jhapa.
All **Proposed** (item 13 on the supervisor list), **Implemented**.

| Part | What | Tested |
|---|---|---|
| Why "My location" failed | The phones opened the plain **http** Wi-Fi link (web log: 192.168.18.99 and .80). Phone browsers give the location only to https pages, so the app could only show its "not available here" note. | Found in `logs/web.log` and `logs/backend.log`. |
| https phone link | `phone_test.sh start` now also starts `https://(Mac's Wi-Fi address):5443` with a test certificate made on the Mac (`logs/phone_https/`, git-ignored, made again when the address changes). The same backend serves the app and the API there (`SERVE_WEB_DIR` setting), so a phone accepts the certificate once. The phone warns once ("not private"): Android Chrome Advanced → Proceed; iPhone Show Details → visit this website. The plain http link still works, without location. | `curl`: app page, `main.dart.js` and `/api/zones` answer over https; `/api/map` asks for login. **Not yet tried on a phone**: the app's browser refuses test certificates, so the location prompt on a real phone is still to be checked. |
| Location code | In a browser the app now asks for the position directly (the browser shows its own question) instead of first using a permission check some phone browsers lack; if GPS gives no fix in 15 s (indoors) it takes the rougher Wi-Fi/mobile-tower position; clearer messages (blocked in settings, GPS off, outside Ilam and Jhapa). | Flutter widget tests (refused on http, outside the area, found). |
| Satellite view | Default on all maps: Esri World Imagery photos with roads and place names on top; a round button switches to the street map and back (remembered on the device). Credit shown on the map. Streamlit maps: satellite, street map and place names as layers. | Browser at phone size: houses, tea gardens and paths visible at zoom 17 near Ilam bazaar; switch works (widget test). |
| Ilam and Jhapa only | District outlines from OpenStreetMap (`5_data_and_sources/geo/`). Backend: a farm, shop, harvest or input-shop place outside the two districts is refused, and the district must be Ilam or Jhapa (`listing_rules.district_at`, `pilot_district`). Maps cannot be moved far away (zoom-out stops at the two districts), a pin outside is refused, place search only returns places in Ilam or Jhapa, a yellow border is drawn on every map. Forms: district is now an Ilam/Jhapa choice in both apps ("other district" removed from My farm). My farm picks the district from the map pin. | Backend unit tests (Ilam bazaar, Fikkal, Mai Pokhari, Birtamod, Kakarbhitta, Bhadrapur inside; two points just across the border in India, Panchthar, Morang, Kathmandu outside); smoke test (outside place 422, shop in Kaski 422); Flutter unit test with the same places; browser: a tap just across the border near Darjeeling is refused, "Pokhara" finds nothing. A rectangle was tried first and wrongly accepted the point in India; that is why the real outlines are used. |

Tests on 25 Nov 2026 (late night): backend **280 passed**, Streamlit **153 passed**, Flutter **41 passed** (`flutter analyze` clean), smoke test **179 passed, 0 failed**, web release build OK. Test accounts used in the browser were deleted.

Kalimati history: 320 market days saved (7 Jan–25 Nov 2026). The run stopped twice: first the Mac lost internet (DNS failures, the script stopped after 3), then Atlas refused the new public IP 27.34.111.106. Add it in Atlas → Network Access, then run `cd 1_backend_server && .venv/bin/python -m app.kalimati.backfill --days 365` to fetch the last ~42 days (finished days are skipped).

- Scan screen fix (3 Dec 2026, **Implemented; Tested** with a new screen test, 55 Flutter tests pass): the crop picker used to start on "I do not know", so a tomato photo went to the all-crops model and got brinjal and bean guesses (found by the student on a phone). It now starts on Tomato. The accuracy line now says what it was measured on: new farms for the tomato model, lab photos for the all-crops model. Not yet re-checked by scanning on the phone.


- Automatic crop check (3 Dec 2026, **Proposed**, experiment only, not in the app): BioCLIP plus a small trained layer accepts 87–100 % of leaves from tomato photo sets it never saw, and rejects other crops it was shown (0–1.5 %), but a crop it was never shown often passes as tomato (chilli 70 %). Needs photos of every local crop before it can be built. Details: `4_leaf_scan_model/README.md`.
- Automatic crop check, second test (3 Dec 2026 afternoon, **Proposed; Tested** on this Mac by leaving one photo set out at a time; **not in the app**): 11 more leaf sets and 6,706 iNaturalist photos downloaded with the student's approval (about 1.5 GB, more than the 1.0 GB estimated because the iNaturalist photos were twice the expected size). 850 iNaturalist photos were the wrong plant (rapeseed under cabbage and turnip, lemons under mandarin, runner beans under beans, insects under pumpkin) and are skipped (`check_inaturalist_taxa.py`). Result on leaf photos from places it never saw: real tomato leaves accepted 86 %; other crops' leaves wrongly called tomato 14 % (was 22 % without iNaturalist); potato 72 → 32 %, pea 63 → 14 %, but **chilli still 52 % and brinjal 58 %**. Needs a second set of chilli and brinjal leaf photos (and local photos) before it is worth building; at best a warning, never a block. Details: `4_leaf_scan_model/README.md` (crop check, step 4).
- Copies between tomato photo sets (found 3 Dec 2026; **fixed and re-tested** the same evening): about 37 of the 550 Pakistan photos are the same pictures as PlantDoc web photos (6 with a different disease name). 46 photos left out (`excluded_copies.csv`); leave-one-set-out re-run on this Mac: average 44 % (was 43 %), Pakistan 49 %, PlantDoc 39 %, so the score was not flattered; app keeps 43 %, installed model unchanged. List: `4_leaf_scan_model/tomato_pakistan_plantdoc_pairs.csv`.

## 3 Dec 2026: Kalimati price agent (Proposed, Implemented, not started)

Asked by the student: an agent that keeps Kalimati's live prices in the app; prepare everything and wait for permission
before starting it; remove the one-year history only once the agent works 100 %.

Found first: the old collector (every 6 hours inside the backend) does work: 790 prices with source `kalimati_auto`,
2083-08-09 to 2083-08-17, last fetched 3 Dec 2026 12:10 Nepal time; history (`kalimati_history`) 37 460 prices,
2082-08-10 to 2083-08-08, so there is no gap between them.

| Part | What | Tested |
|---|---|---|
| Agent | `app/kalimati/agent.py` + rules in `agent_rules.py`: hourly in the morning (06:00–14:00 Nepal time, our guess, not a published time) until today's list is in, then every 6 h; fills missed days (20 s apart, at most 7 per visit, never more than 2 months back); 30 min retry after a failure, 6 h after 3 failures, 24 h after HTTP 403/429; skips a turn if any copy visited less than 45 min ago (backend on 8000 and 8001 never double the requests). Saves with source `kalimati_auto`; a page that does not read cleanly saves nothing | 19 unit tests (`tests/test_price_agent.py`, pretend Kalimati and database), **349 backend tests passed** on 3 Dec 2026 |
| Visit log | `price_agent_runs` (kept 120 days) and `price_agent_days` (one record per Nepal day: saved / no_list / same_list) | unit tests |
| Switch | `PRICE_AGENT=true` starts it inside the backend and replaces `PRICE_COLLECT_EVERY_HOURS`. **Off**: `start_krishak.sh` still uses the old 6-hour loop until the student says start | imports checked; not run |
| Status | `python -m app.kalimati.agent --status` (database only) and `GET /api/admin/prices/agent-status` (admin) | `--status` run on 3 Dec 2026 against Atlas: "never_ran", newest prices 2083-08-17. Endpoint not called yet |
| "Works 100 %" | 14 Nepal days in a row handled (list saved or none published) and no refusal in that time; plus the student compares 3 days by hand with the Kalimati website | Pending |
| Remove history | `app/scripts/remove_price_history.py`: refuses until the agent is ready; test mode unless `--yes`; keeps the newest 60 market days by default (the 2-month trend chart needs them); never touches the CSV | unit test for which days are kept; not run |
| App | No Flutter change: the price screens already read the newest prices from the backend | Pending: admin screen for the agent status (optional) |

**Test visit, 3 Dec 2026** (`python -m app.kalimati.agent --once --dry-run`, one request to kalimatimarket.gov.np, nothing
saved): page read cleanly, list dated 2083-08-17, 112 prices, 1 row skipped (the table heading "कृषि उपज", expected).
Same 112 items as already in the database for that date, and the three prices compared (गोलभेडा ठूलो(नेपाली) 60–70 avg
65, गोलभेडा सानो(लोकल) 15–25 avg 19.17, आलु सेतो 32–36 avg 33.67) match exactly. The agent itself is still off.

**Switched on, 3 Dec 2026 17:35 Nepal time** (with the student's OK): `start_krishak.sh` and `phone_test.sh` (port 8000
backend) now start the backend with `PRICE_AGENT=true` instead of `PRICE_COLLECT_EVERY_HOURS=6`; the https copy on 5443
runs no collector. Backend restarted with `start_krishak.sh`. First real visit at 17:35: `live`, `same_list`, list
2083-08-17, 112 prices (today's list was already saved by the old loop), so today counts as handled; next visit about
6 hours later. Price dashboard still answers with all 5 crops, not stale, no demo data. The agent's own messages do not
appear in `logs/backend.log` (uvicorn shows only warnings from our code); use `python -m app.kalimati.agent --status`.
**Day 0 of 14** for "works 100 %". History not removed.

**Admin "Kalimati price agent" card, 3 Dec 2026** (Proposed, Implemented): at the top of the admin Prices tab
(`PriceAgentCard` in `lib/features/prices/price_dashboard.dart`), above "Enter a price by hand". Shows the agent's state
in words (colour by state), last visit in Nepal time, newest price date (Nepali date), days in a row handled out of 14, and
whether the old history may be removed. If the status cannot be loaded it shows a quiet grey note. 13 new texts in
`tool/texts/i18n_admin.py`; **the Nepali is a first draft and needs a Nepali speaker to check it**. Tests: `flutter analyze`
no issues, **56 Flutter tests passed** (new: "admin: Prices tab shows the Kalimati price agent card", pretend backend);
web app rebuilt (build 20261203174128) and the backend restarted; the restart made no extra Kalimati visit (still only
the 17:35 visit: the 45-minute guard worked on the real backend). **Browser check 3 Dec 2026** (localhost:8000, Claude's
built-in browser at 375 × 812, real backend, build 20261203174128, a throwaway test admin made with the student's OK and
deleted afterwards: 1 user, nothing else created): the admin Prices tab shows the green card at the top: "Working: today's
Kalimati list is saved.", last visit 2026-12-03 17:35, newest prices 2083-08-17 (Nepali date), 0 of 14 days, keep the old
history; `GET /api/admin/prices/agent-status` answered 200; no console errors. Seen in English only, not in Nepali, and
not yet on a real phone.

### 3 Dec 2026 (evening): price agent review, 5 problems found and fixed (Implemented, Tested by unit tests)

Asked by the student to check the agent for problems and fix them. Each problem first got a test that failed, then the fix.

| Problem | Fix | Test |
|---|---|---|
| After a restart at night the next visit was worked out twice from the last visit, so it came too early (e.g. 05:05 instead of 06:05) | `wait_before_next_check` works out the time of the next visit, then subtracts now; in the evening it also waits for 06:05 next morning | `test_restart_at_night_waits_for_the_morning_not_less` |
| A missed past day that kept failing slowed the daily visits to every 30 min / 6 h and made the status say "failing" | only home-page visits count for retries and health; a refusal on any request still means a day off | `test_missed_day_failures_do_not_slow_the_live_visits` |
| If the backend was off yesterday, the early-morning visit filed yesterday's list under today, so the agent stopped hourly checks | after missed days are filled, today's record is removed if its list belongs to an earlier day | `test_yesterdays_list_found_after_a_missed_day_does_not_mark_today_done` |
| Every visit saved the same list again with a new time, so the app's "prices are old" warning could never appear (also true of the old 6-hour loop) | only new or changed prices are saved | `test_same_list_again_does_not_make_old_prices_look_new` |
| Every backend restart made a visit at once (unless the last was under 45 min ago), whatever the schedule | a turn first checks whether a visit is due and otherwise just waits | `test_a_restart_keeps_to_the_schedule` |

Tests: **354 backend tests passed**, **56 Flutter tests passed** (3 Dec 2026). Backend restarted at 17:53 with the fixes: no
extra Kalimati visit; next visit worked out as 23:35 Nepal time; app prices 2083-08-17, not stale, 112 items. The fixes have
not yet been seen working over a real morning (first chance: 4 Dec 2026 from 06:05).

**Admin "Kalimati price agent" card removed, 3 Dec 2026 18:04** (the student asked to take it off the app screen):
`PriceAgentCard`, its 13 texts (English + Nepali) and its screen test were removed; the admin Prices tab is back to
"Enter a price by hand" above the price board. The agent itself keeps running in the backend, and its status is still
available with `python -m app.kalimati.agent --status` and `GET /api/admin/prices/agent-status`. `flutter analyze` no issues,
**55 Flutter tests passed**; web app rebuilt (build 20261203180411, the card's text is no longer in it); backend restarted.

## 3 Dec 2026 (evening): app prices now match Kalimati exactly (every variety, no combined price)

The student found the app's crop prices differed from Kalimati's. **Checked:** the agent and the database were right
(Kalimati's home page read again at about 18:10: all 112 prices for 2083-08-17 identical to the database). **Cause:** the
price screen showed one "typical" price per crop, a simple average of Kalimati's varieties (e.g. tomato Rs 43.9 = the
average of five tomato varieties from Rs 19.17 to Rs 65), a number Kalimati never shows. Its change badge compared those
averages too. Asked by the student: show every variety with its own price, carefully.

| Part | What changed | Tested |
|---|---|---|
| Backend (`price_summary.py`, `routers/price_dashboard.py`, `price_dashboard_schemas.py`) | No `typical` any more. Each crop card has Kalimati's lowest and highest and every variety (`items`) with its exact Kalimati min / max / average, its own previous market day, that day's average and its change. History takes `item` for one variety's own prices. Green beans can now be asked for in `/api/prices/latest?crop=` (was refused) | 5 new tests (`tests/test_price_dashboard.py`, with Kalimati's real tomato prices of 2083-08-17), summary tests updated; **359 backend tests passed** |
| App price screen (`lib/features/prices/price_dashboard.dart`) | Crop cards (price screen and homes): Kalimati's lowest–highest for the crop and the number of varieties. The crop in focus lists every variety (low–high, average, change); tap one to see its Kalimati average, change against its own previous day ("Rs 25 on 2083-08-16"), lowest/highest and its own trend chart. The table lists every variety of the 5 crops grouped by crop. The up/down/same counts are per variety. A variety with no average (a hand-entered price) shows its lowest–highest; nothing is invented | `flutter analyze` no issues; **56 Flutter tests passed** (new: "prices: every variety shows its own Kalimati price, and tapping one shows it"; farmer home now checks "Rs 15–70") |
| Texts | 5 new (`pd_counted_by_variety`, `pd_pick_variety`, `pd_kalimati_avg`, `pd_no_avg`, `pd_prev_avg`), `pd_all_crops` reworded, `typical` / `pd_table_typical` / `pd_table_crop` removed. **Nepali is a first draft: needs a Nepali speaker** | strings test passed |
| Real data check | Backend restarted, web app rebuilt (build 20261203181658). All 15 varieties of the 5 crops in `/api/prices/dashboard` compared by script with Kalimati's page read at about 18:10: same 15 items, no price different | script, 3 Dec 2026 |
| Browser check | Claude's built-in browser, 375 × 812, logged out ("See market prices"), real backend: crop cards Tomato Rs 15–70, Potato Rs 32–50; counts 1 up, 8 down, 6 same (15 varieties); tomato's 5 varieties listed with Kalimati's numbers; tapping गोलभेडा सानो(लोकल) shows Rs 19.17, lowest 15, highest 25, −23.3 % against Rs 25 on 2083-08-16, and the chart loads that variety's history (request with `item=`); table of all varieties shown; no console errors | English only; Nepali screen and home screens not looked at in the browser (home checked by widget test); not on a real phone |


## 3 Dec 2026 (evening): item names in English when the app is in English (Proposed, Implemented)

Asked by the student: show the Kalimati item (vegetable) names in English when the app language is English, and in
Nepali when it is Nepali. **The English names are Kalimati's own**, from its English price page
(https://kalimatimarket.gov.np/lang/en), not our translation, so they keep Kalimati's spelling (e.g. "Cauli Local",
"Tomato Small(Local)", "French Bean(Local)"). The prices themselves did not change.

| Part | What changed | Tested |
|---|---|---|
| How names are found (`app/kalimati/english_names.py`) | Kalimati's Nepali and English pages list the same rows in the same order. Rows are paired by position, and a pair is kept only when its lowest, highest and average prices are identical on both pages, so a name cannot land on the wrong item. If the two lists differ in length or more than 3 rows disagree, nothing is saved | 8 new unit tests (`tests/test_english_names.py`), pretend pages, no internet |
| Names file (`5_data_and_sources/kalimati/item_names_en.csv`) | 112 names, one per Kalimati item, with the BS date of the list and when it was checked (3 Dec 2026, 18:22 Nepal time). One extra request to Kalimati's English page was made for this, after the polite 20 s pause | all 112 pairs had identical prices on both pages (script, 3 Dec 2026) |
| API (`/api/prices/latest`, `/api/prices/dashboard`) | Each price now carries `item_name_en` (empty when Kalimati's English page has not named the item yet). Added when answering; the database is not changed | unit test (`test_price_answers_carry_the_english_name`); **367 backend tests passed**. Real API not checked yet: see the browser row |
| Price agent | When a new item has no English name, the agent reads Kalimati's English page once (after the 20 s pause), at most once in 24 hours, even when that read fails. A failure never stops prices being saved. Recorded in `price_agent_runs` as kind `english_names` | 2 unit tests (`test_agent_fetches_english_names_once_when_an_item_has_none`, `test_agent_tries_english_names_at_most_once_a_day_even_when_it_fails`) |
| App (`lib/features/prices/price_dashboard.dart`, `prices_screen.dart`) | English: English names on the crop's variety list, the selected variety, the table and All items, all sorted A–Z by the English name (varieties too, added after the browser check showed "Potato White" between two "Potato Red" rows in Nepali order). Nepali: Nepali names, as before. An item with no English name shows its Nepali name in both languages. Search on All items finds an item by either name | `flutter analyze` no issues; **59 Flutter tests passed** (pretend backend; new: Nepali price screen shows Nepali names, English All items shows "Ginger", an unnamed item stays Nepali, a Nepali search finds it; `logic_test.dart`: variety order in English and Nepali with Kalimati's real potato names) |
| Real API | After the student added the new IP in Atlas > Network Access (the first try at 18:38 was refused), `/api/prices/latest` answered 200 with 112 items for 2083-08-17, **all 112 with an English name**; `/api/prices/dashboard` gave the 15 varieties with English names (e.g. गोलभेडा सानो(लोकल) = Tomato Small(Local), 19.17) | script, 3 Dec 2026 |
| Browser check | Claude's built-in browser, 375 × 812, logged out ("See market prices"), real backend. **English:** tomato's 5 varieties in English with Kalimati's prices; tapping Tomato Small(Local) shows Rs 19.17, lowest 15, highest 25, −23.3 % and its chart; the table of all varieties in English; All items 112 items A–Z (Amla, Apple(Fuji) …); search "cauli" finds the 3 cauliflower items, a Nepali search गोलभेडा finds the 5 tomato items shown in English. **Nepali:** varieties, table and All items (112) in Nepali, as before. After the order fix (web app rebuilt): potato varieties read Red(Indian), Red(Long), Red(Round), White. No console errors | 3 Dec 2026, evening. Nepali seen before the order fix (that code path did not change; unit test covers it). Not on a real phone |

No new screen texts (the names come from Kalimati). Nothing in the Nepali screens changed.


## 3 Dec 2026 (night): tap Up / Down / Same / No data to see which vegetables (Implemented, Tested)

Asked by the student: the Kalimati market box on the price screen showed only the numbers (e.g. 1 up, 8 down, 6 same).
Now each box can be tapped and lists the varieties behind its number. A screen addition on the Baseline price
dashboard: same data from `/api/prices/dashboard`, no new backend code, no new rules, nothing invented.

| Part | What changed | Tested |
|---|---|---|
| App (`lib/features/prices/price_dashboard.dart`) | Tapping a box opens a list (a sheet from the bottom on a phone, a dialog on a tablet or computer): picture, variety name (Kalimati's English name in English, Nepali in Nepali), crop, "compared with <previous market day>", Kalimati average (or lowest–highest when there is no average) and the change in %. Up and Down are sorted biggest change first. The list repeats the wholesale-not-farm-gate note. No data lists crops with no Kalimati price and varieties with no earlier market day. An empty group says so. Tapping a line closes the list, shows that variety (its price, change and chart) and scrolls it into view. The small arrow on the boxes shows only when there is room (on a phone it cut "No data" to "No d…") | `flutter analyze` no issues; **65 Flutter tests passed** (pretend backend; new: "prices: tapping Up, Down or No data lists those vegetables; tapping one shows it": Up lists Tomato Big(Nepali) +2.5 %, Down lists Tomato Small(Local) −4.1 % and tapping it shows Rs 19.17 and loads its chart, Same says the group is empty, No data lists potato) |
| Texts (`lib/i18n/strings.dart`) | 7 new (`pd_list_up`, `pd_list_down`, `pd_list_same`, `pd_list_none`, `pd_list_help`, `pd_list_empty`, `pd_list_no_prev`); `pd_counted_by_variety` now ends "Tap a box to see which ones." **Nepali is a first draft: needs a Nepali speaker** | strings test passed |
| Browser check | Web app rebuilt with `start_krishak.sh` (22:59). Claude's built-in browser, logged out ("See market prices"), real backend, prices of 2083-08-17: wide screen, Down (8) listed Tomato Small(Local) −23.3 %, Tomato Small(Tunnel) −20.0 %, Tomato Small(Terai) −17.2 %, Cauli Terai −6.7 %, Potato Red(Indian) −6.0 %, French Bean(Local) −3.2 %, French Bean(Hybrid) −3.2 %, Potato White −0.5 %; tapping Cauli Terai switched to Cauliflower and showed Rs 17.5, −6.7 %. At 375 × 812: Same (6) opened as a bottom sheet with its 6 varieties at 0.0 %. No console errors | 3 Dec 2026, English only. Nepali screen not looked at in the browser; not on a real phone |


## 3 Dec 2026 (night): opening animation when the app starts (Implemented, Tested in the browser)

Asked by the student: an attractive opening animation with the logo. Look and feel only: no new feature, no backend
change, no new screen texts (it uses the existing `app_name` and `tagline`).

| Part | What changed | Tested |
|---|---|---|
| App (`lib/widgets/splash.dart`, `lib/main.dart`) | `KsSplash` plays once per app start on top of the app, about 3.4 s (slowed down from 2.1 s the same night at the student's request, so people can see each step; fade-out 0.75 s), on a deep green screen: thin rings spread out from the middle, the white logo square springs in with a small turn, the leaf grows out of its stem with a soft bounce, a glint sweeps across it, "Krishak Sathi" rises and its letters close up, the Nepali name follows, a short gold line grows, the tagline fades in (in the chosen language; Nepali before a language is chosen). It leaves (fade and gentle zoom) only after the saved login has been checked; if that is slow (no internet) a small spinner shows under the tagline. A tap skips it. With "reduce motion" on in the phone settings it is shown still for 1.2 s | `flutter analyze` no issues; **68 Flutter tests passed** (3 new in `test/splash_test.dart`: shows the names and tagline then leaves when ready; waits with a spinner while not ready; a tap skips it). The 65 older tests still pass with the splash in front. After the slow-down: `flutter analyze` of the splash files no issues, the 3 splash tests passed; the full run first failed because unrelated price-picks work in `app_state.dart` / `price_dashboard.dart` was being changed at the same time. Once that work was finished: **`flutter analyze` no issues, all 73 Flutter tests passed** (4 Dec 2026, 07:03) |
| Start screens (`web/index.html`, Android `launch_background.xml`, `values/colors.xml`) | The web page and the Android start screen are green (#185438) instead of white, so there is no white flash before the animation. iOS start screen not changed (still the Flutter default) | web: seen in the browser. Android: not run on a phone or emulator |
| Browser check | Release web build (`flutter-web-check`, localhost:5051), Claude's built-in browser at 375 × 812, logged out, real backend on :8001: screenshots during the animation showed the rings and the leaf growing, then the name, Nepali name, gold line and Nepali tagline, then the fade into the language screen. No console errors | 3 Dec 2026 at the old 2.1 s timing. **Slower timing checked 4 Dec 2026** on the app at localhost:8000 (rebuilt with `start_krishak.sh`), 375 × 812, real backend, English saved: screenshots about 1 s apart showed the leaf grown inside the rings, then the name with the gold line growing, then the full tagline, then the login page after about 5.5 s from the reload (page loading included). No console errors. Not on a real phone; "reduce motion" and the slow-login spinner checked by widget tests only |


## 3 Dec 2026 (late night): my main crops on the price screen; all Kalimati items counted (Proposed, Implemented, Tested)

Asked by the student: the price dashboard showed only the 5 crops. Users should keep their own "main crops" (add a
favourite, remove one) so they need not search the long All items list, and the Up / Down / Same box should count all
of Kalimati's list. Decided with the student: any Kalimati item can be added; the list is saved on the account
(on the device when not logged in); **only for following prices**, selling stays the 5 approved crops; the box counts
all items. Supervisor list item 22.

| Part | What changed | Tested |
|---|---|---|
| Backend: rules (`app/price_pick_rules.py`) | A pick is `crop:<one of the 5>` or `item:<Kalimati item_key>`; at most 30, order kept, repeats dropped; default = the 5 crops; an emptied list stays empty | `tests/test_price_picks.py` (5 tests) |
| Backend: changes of every item (`app/price_changes.py`) | Every Kalimati item of a day with its own change since its own previous market day, in 2 database requests (plus one per item missing for weeks), instead of one request per item | tests in `tests/test_price_dashboard.py`: onion +10 %, ginger compared with an older day, garlic with no earlier price |
| Backend: API | `/api/prices/dashboard?pick=…` (cards in the user's order; each card has `pick`, `kind`; plus `all_items` and `price_date_bs`); `/api/prices/latest` items carry their change; `/api/prices/history?item=` works for any item without `crop`; new `GET/PUT /api/me/price-picks` (any logged-in role; an item Kalimati never listed is refused) | 6 new dashboard tests + 5 pick tests; **409 backend tests passed**; **smoke test 273 passed, 0 failed** (server restarted with the new code) |
| Real API check | 3 Dec 2026, 23:23, prices of 2083-08-17: `all_items` 112 items (19 up, 14 down, 79 same), all 112 with a change; picks `item:प्याजसुकेको(भारतीय)` + `crop:tomato` gave an Onion Dry (Indian) card (Rs 68–72) and the tomato card; `?pick=` gave no cards; onion's own 7-day history loaded. Timing: first dashboard answer 2.3 s, then about 0.5 s; `/latest` 0.3 s | script against localhost:8000 |
| App (`lib/features/prices/price_dashboard.dart`, `prices_screen.dart`, `home/home_screen.dart`, `state/app_state.dart`, `api/api_client.dart`, `api/models.dart`) | "My main crops" heading with **Add or remove**; crop cards for the user's list plus an Add or remove card; a sheet with search: my main crops (star to remove), then the 5 crops and every Kalimati item to add. A star on the crop in focus, in the Up / Down / Same lists and on every All items row. A single item gets its own card (price, change, chart); a crop keeps its variety list. The market box counts all items ("All 112 Kalimati items of the day…"); tapping an item that is not a main crop shows it on its own. All items shows each item's change (Low–High hidden on narrow phones). The homes show the user's main crops too. A list made before logging in moves to an account that never had one | `flutter analyze` no issues; **72 Flutter tests passed** (3 runs in a row). New: "Up, Down, Same and No data count ALL Kalimati items…", "my main crops: add any Kalimati item with the star, remove a crop, kept on the account", "the star on All items keeps an item in my main crops" |
| Bugs found while testing and fixed | (1) Nepali "Add or remove" button ran off a phone screen: now wraps. (2) In the browser, a slow first load finished after the load for a just-added item and the new card disappeared: older answers are now ignored. (3) An unexpected answer from `/api/me/price-picks` crashed the login step in a test: now the device's list is kept | screen test; browser (below); `leave_text_boxes_test` |
| Texts (`lib/i18n/strings.dart`) | 10 new (`pd_my_crops`, `pd_my_crops_n`, `pd_edit_picks`, `pd_edit_title`, `pd_edit_help`, `pd_add_more`, `pd_whole_crop`, `pd_pick_add`, `pd_pick_remove`, `pd_no_picks`); `pd_counted_by_variety`, `pd_list_help`, `pd_list_empty`, `pd_all_crops` reworded. **Nepali is a first draft: needs a Nepali speaker** | strings test passed |
| Browser check | Web app rebuilt (build 20261203232613). Claude's built-in browser, wide window, logged out, real backend: box 19 up / 14 down / 79 same of 112; Add or remove → search "onion" listed Onion Dry (Indian) Rs 68–72 and Onion Green Rs 100–150; star on Onion Dry (Indian) → its card appeared (−0.5 %) and was saved on the device; tapping it showed Rs 69.33, Rs 69.71 on 2083-08-16, lowest 68, highest 72 and its 2-week chart (−25.0 % over 14 market days); All items showed stars and changes. No console errors | 3 Dec 2026, English only. **Not checked by hand: logged in (saving on the account), Nepali screen, phone width, a real phone.** The browser pane still has Onion Dry (Indian) in its list |

Note: while doing this, `dart format` was run on the whole `lib/` folder by mistake and re-wrapped long lines in about
25 files (spacing and line breaks only, no code change; `lib/i18n/texts.g.dart` was re-made with
`tool/export_strings.py`). Three places then needed `{ }` around one-line `if`s (`zone_guide.dart`, `prices_screen.dart`).

### Same night, two more requests: pictures for the other items, and at most 5 main crops (Implemented, Tested)

| Part | What changed | Tested |
|---|---|---|
| Pictures (`lib/widgets/item_art.dart`) | Items outside the 5 crops get the closest emoji, found from Kalimati's English name (Nepali when none): 🍎 🍌 🍇 🍊 🍋 🍍 🍓 🥝 🍐 🍉 🥥 🥑 🍈(papaya) 🧅 🧄 🥕 🫑 🌶️ 🍆 🥦 🍠 🍄 🥒(cucumber, gourds, squash) 🌿(herbs) 🥬(leafy greens). No picture is forced: ginger, peas, beans, radish, okra, pomegranate, tofu, pumpkin and others get a neutral basket. Only emoji from Unicode 13 or older (Android 11 phones); 🫚 ginger / 🫛 peas / 🫘 beans need Android 14 and were left out. The 5 crops (and their varieties) keep the drawn pictures. Shown on the crop cards, the crop in focus, the table, the Up / Down lists, the Add or remove sheet and every All items row. On the web the emoji font is downloaded once, so it needs internet the first time | `logic_test.dart`: real Kalimati names (Pineapple is 🍍 not 🍎, Green Peas is not 🍐, a Nepali-only name works); browser: 🍎 apple, 🧅 onions, 🥦 🫑 🥕 🌶️ on All items |
| At most 5 main crops (student's decision) | Server: `MAX_PICKS = 5`; saving a 6th is refused ("Remove one before adding another", 422); the dashboard refuses more than 5; a list saved before the limit shows its first 5. App: the sheet says "My main crops (5 of 5)" and a note; a star on a 6th item shows "You already have 5 main crops … first remove one" and saves nothing | 2 new backend tests (**410 passed**); **smoke test 273 passed**; Flutter tests reworked: adding ginger to the full list is refused and nothing is saved, then remove potato and add ginger; All items star on a full list shows the message (**73 Flutter tests passed**) |
| Browser check | Web app build 20261203233433, wide window, logged out, real backend. The old 6-item list in the browser showed its first 5. Sheet: "My main crops (5 of 5)" + note; star on Apple(Fuji) → "You already have 5 main crops"; removed Cabbage, added Onion Dry (Indian) → cards Tomato, Potato, Cauliflower, Green beans, 🧅 Onion Dry (Indian) −0.5 %. All items rows with pictures and changes. No console errors | 3 Dec 2026, English only; not logged in, not Nepali, not phone width, not a real phone |
| Texts | New `pd_picks_full_title`, `pd_picks_full`; `pd_my_crops_n` now "({n} of {max})"; `pd_edit_help` says "up to 5". **Nepali first draft** | strings test passed |

### 4 Dec 2026: tap any item on All items to see its details (Implemented, Tested)

Asked by the student: tapping an item on the All items tab should show the same details as a main crop.

| Part | What it does | Checked |
|---|---|---|
| App (`price_dashboard.dart` `PriceItemPage`, `prices_screen.dart`, `api/models.dart`) | Every All items row can be tapped. It opens a page with the same card as a main crop: picture, star, Kalimati average, change badge, previous market day's average, lowest and highest, and the price trend chart (1 week / 2 weeks / 1 month / 2 months). The wholesale-price note is shown at the top. Back returns to All items. No backend change (it uses the existing `/api/prices/latest` row and `/api/prices/dashboard/history?item=`) | `flutter analyze` no issues; **74 Flutter tests passed**. New: "prices: tapping any item on All items opens the same detail as a main crop" (Ginger: Rs 90, previous day 2083-08-04, lowest/highest, chart, star, history asked by item without crop, back to the list) |
| Browser check | Web app build 20261204071037, wide window, logged out, real backend (**demo prices**): All items → Apple(Fuji) → page with 🍎, Rs 325, "Rs 325 on 2083-08-16", lowest Rs 300 / highest Rs 350, 2-week chart, star; back → All items. Second check: Onion Dry (Indian) (−0.5 %, Rs 69.71 the day before, chart −25 % over 14 market days) wide, and Avocado at phone width 375 px (fits, no overflow). No console errors | 4 Dec 2026, English only; not logged in, not Nepali, not a real phone |
| All 3 kinds of account | Farmer and buyer (shop owner) already opened the same price screen (Main crops / All items). The admin's Prices tab had only Main crops, so an admin could not open All items at all: it now uses the same two tabs and keeps the "Enter a price by hand" button above Main crops (`AdminPricesScreen` → `PricesTabs(titleKey:, header:)`) | The detail test now runs once per role: **prices (farmer / buyer / admin): tapping any item on All items opens the same detail as a main crop**, all 3 passed; `flutter analyze` no issues; **82 Flutter tests passed** (pretend backend). Web build 20261204072543 |
| By hand, logged in as each role | The student logged in (Claude's built-in browser, phone-sized window, real backend, **demo prices**), Claude did the checks. **Farmer:** All items → Garlic Dry Nepali: Rs 248.33, +0.7 %, Rs 246.67 on 2083-08-16, lowest 230 / highest 260, chart, star; back to the list. **Shop owner (buyer):** Chilli Green(Long): Rs 75, +23.0 %, Rs 61 the day before, 50–120, chart; back kept the search. **Admin:** the Prices tab now shows Main crops / All items; "Enter a price by hand" still opens its form (closed without saving); Cauli Terai: Rs 17.5, −6.7 %, Rs 18.75 the day before, 15–20, chart; back to the list. No new console errors (one 404 was `/api/me/shop`: that shop owner has no shop place yet) | 4 Dec 2026, web build 20261204073258; English; not a real phone |
| Nepali, by hand | Logged out, phone-sized window, real backend (**demo prices**): सबै वस्तु → आलु रातो(भारतीय): drawn potato picture, रु 33.83, −6.0 %, "2083-08-16 मा रु 36", न्यूनतम रु 32 / अधिकतम रु 36, chart with १ हप्ता … २ महिना; nothing cut off; back to the list. Seen: the range buttons use Nepali digits (१, २) while prices use 0–9 (already so before; for the Nepali reviewer to decide). **Nepali first draft** | 4 Dec 2026; not a real phone |
| Bug found in that check, fixed | A main-crops list made before logging in was copied into **every** new account that logged in on the same browser (the shop owner and the admin got the farmer's list with Amla). Now it is moved to the first account only and then taken off the device (`AppState._loadAccountPicks`). Lists already saved on accounts are not changed | New test "main crops made before logging in go to the first account only…": fails without the fix, passes with it; **83 Flutter tests passed**; `flutter analyze` no issues |
| Note | `dart format` was run on `price_dashboard.dart` and `app_flow_test.dart`; with no line width set in `analysis_options.yaml` it wraps at 80 characters (the code is mostly written ~120 wide). Spacing only, no behaviour change | — |

## 4 Dec 2026: photos are added with the new harvest, not after publishing (Proposed, Implemented, Tested with stand-ins)

Asked by the student: "when the farmer lists the new harvest he has to add photos at the same time, not after
publishing". Part of supervisor item 3 (crop photos).

| Part | What it does | Checked |
|---|---|---|
| Backend (`app/photo_rules.py`, `routers/listings.py`, `routers/photos.py`, `listing_schemas.py`) | `POST /api/listings` takes `photos` (base64 JPEGs, at most 5). All photos are checked first; a bad one refuses the whole harvest, so nothing is half saved. **Publishing needs at least one photo** (422); a draft may have none. A draft or paused harvest without photos cannot become active (409). The last photo of a published harvest cannot be removed (409): add another first, or pause | **8 new unit tests** (`tests/test_listing_photos_first.py`), **436 backend tests passed**; **smoke test 298 passed, 0 failed** against Atlas (6 new checks: publish without photo refused, draft without photo saved, that draft cannot be published until it has a photo, publish with a photo, the only photo of a published harvest cannot be removed). The smoke test's other harvests now send a photo too |
| App (`lib/features/listings/listings_screens.dart`) | The new harvest form has a "Photos of the harvest" box (add up to 5 from the gallery or camera, remove with ×). The review page shows them and can still add or remove; **Publish harvest** stays off with a yellow note until there is a photo; **Save as draft** works without. The harvest and its photos go in one request. On My harvests, the × is hidden on the last photo of a published harvest. The photo chooser is shared with the "Photos" button on a harvest card (`choosePhoto`) | `flutter analyze` no issues. **2 new screen tests** (pretend backend, a 1-pixel picture instead of the camera): publish is off without a photo, add two and remove one, publish sends the harvest with its photo in one request; a draft is saved without a photo. Full run: 85 passed, **3 failed**: "farmer: home, my listings, accept an order, log out", "main crops … first account only", "changing the language keeps the open screen". All three fail at Profile / log out, which this change does not touch; `profile_screen.dart` was being changed by another Claude session at the same moment (12:25–12:27). To re-run once that work is finished |
| Texts | `new_photos_title`, `new_photos_help`, `new_photos_needed` in `tool/texts/i18n_listings.py`. **Nepali first draft** | export_strings.py wrote all texts in both languages |
| By hand | Web build 20261204122640, logged in as a farmer (the student logged in), phone-sized window: the form shows "Photos of the harvest" with "Photos (0/5)" above Review; the review page without a photo shows the yellow note, **Publish harvest greyed out**, Save as draft and Edit details available. **Not yet seen by hand:** adding a real photo and Publish turning on (the page reloaded to another session's newer build 20261204123134 before a photo was chosen, which logged the farmer out; nothing was saved) | 4 Dec 2026, English only |

## 4 Dec 2026: profile pictures (Proposed, Implemented, Tested in tests and the web)

The student asked that every user can upload their own photo as a profile picture, or pick a ready-made picture
that ships with the app, and change it any time.

| Part | What | Checked |
|---|---|---|
| Backend rules (`app/avatar_rules.py`) | A user record has `avatar` (none, `preset:1`..`preset:4` or `photo`) and `avatar_v` (counts changes). The app receives `preset:N`, `photo:V` or nothing. Profile photos: JPEG only, at most 60 000 bytes (listing photos may be 250 000); `photo_rules.decode_photo` got a `max_bytes` setting for this | 9 unit tests (`tests/test_avatars.py`); all 436 backend tests pass |
| Backend endpoints (`app/routers/avatars.py`) | `PUT /api/me/avatar/preset` {"preset": 1-4}, `PUT /api/me/avatar/photo` {"image_b64"}, `DELETE /api/me/avatar`, `GET /api/avatars?ids=a,b` (keys of up to 60 people at once), `GET /api/users/{id}/avatar` (the JPEG). One photo per person in the `profile_photos` collection, keyed by the user's id, so a new photo replaces the old one; choosing a ready-made picture or removing deletes the photo. `/api/me` and the login answer include `avatar`. **Who sees whose picture:** myself; admins everyone; anyone a farmer with an active listing; the other side of an order or price offer I am in. Anyone else gets "no picture", so the lookup does not reveal who has an account. No new settings | 10 smoke-test checks, 298 passed, 0 failed (4 Dec 2026, against Atlas; the smoke test now also deletes `profile_photos`) |
| Ready-made pictures (`lib/widgets/avatar_art.dart`) | Four original drawings made in code like the vegetables (`veg_art.dart`): 1 farmer with a straw hat, 2 vegetable basket (tomato, cabbage, beans), 3 leaf, 4 tractor. No picture files, no photos of real people, nothing to licence; they cost no database space (only the number is stored) | screen test draws all four at 20, 64 and 200 px |
| App (`lib/widgets/avatar.dart`, `avatar_pick.dart`, `lib/features/profile/profile_picture.dart`) | "Profile picture" card on Profile (below Language, so the language buttons stay in view on a phone): the 4 pictures (chosen one ringed with a tick), **Upload a photo** (sheet: phone's photos, or take a photo now; the camera opens only when tapped), **Remove picture**. The photo is cut to the middle square and shrunk to 400 × 400 (smaller if needed to stay under 55 KB). Shown in the Home greeting circle (initials when none), the Profile header, next to the farmer's name on listing cards, and before "With …" on order and offer cards. Other people's pictures are asked for in **one** call per screen and kept 10 minutes | 5 screen tests (`test/profile_picture_test.dart`, own pretend backend): choose then remove; upload from the gallery (pretend picker); listing cards make one lookup call; photo becomes 400 × 400 under the limit |
| Texts | `tool/texts/i18n_avatar.py` (registered in `i18n.py`). **Nepali first draft** | `export_strings.py` wrote 1133 texts per language |
| Other tests | Two existing screen tests (`app_flow_test.dart`, "log out") scrolled with `scrollUntilVisible`, which only worked because Log out fitted on the screen; Profile is longer now, so they use `ensureVisible` on the button | those tests pass. Whole Flutter suite at the end: **91 passed, 1 failed**; the failing one is a new calls test ("the talking screen with the sound meter fits a small phone") from the calls work going on at the same time, not from profile pictures. `flutter analyze`: no issues |
| By hand | Web app rebuilt with `start_krishak.sh`; Claude's built-in browser at phone size (375 × 812), real backend, throwaway farmer and buyer made for the test and **deleted afterwards** (0 left): farmer chose the tractor (Profile and Home changed at once), Nepali shown, upload sheet opened, Remove brought "PF" back; a photo was then uploaded **through the API**; the buyer saw it next to the farmer's name on the listing card and on the order card (one lookup call, one photo download) | **Not checked:** choosing a real photo from a gallery or taking one with a camera (the browser tool cannot pick a file), a real phone, iPhone, the Android app build |

