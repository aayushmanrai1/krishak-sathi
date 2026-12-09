# KRISHAK SATHI: PRODUCT REQUIREMENTS DOCUMENT (PRD)

Written 3 Dec 2026, from the approved synopsis (as recorded in [SUPERVISOR_APPROVAL_LIST.md](SUPERVISOR_APPROVAL_LIST.md)) and the code as it is now.
Final-year BIT (Hons.) project, Lincoln University College.
Markdown copy of `PRD.txt`, made 8 Dec 2026. The content is the same; only the file name and layout changed.

This document says WHAT the product must do and WHY. HOW it is built is in [ARD.md](ARD.md) (architecture requirements)
and [ARCHITECTURE.md](ARCHITECTURE.md). What is tested, and when, is in [STATUS_AND_TEST_CHECKLIST.md](STATUS_AND_TEST_CHECKLIST.md).

**Status labels used below:**

- **Baseline**: in the approved synopsis
- **Proposed**: added later, needs supervisor approval
- **Implemented**: code written
- **Tested**: checked by actually running it (where and when is given)
- **Pending**: not built

---

## 1. The problem

Small vegetable farmers in Ilam and Jhapa usually sell through middlemen. They often do not know the current market price, find it hard to reach buyers directly, and have little written, trustworthy guidance on growing their crops. Buyers (shop owners, hotels, traders) on the other side cannot easily see who is selling what nearby.

## 2. The goal

Build a simple phone app that lets farmers:

- sell their harvest directly to buyers,
- see wholesale reference prices before they agree a price,
- get crop guidance taken from a verified book, not from guesswork,

and lets buyers find and order produce from farms near them. An admin keeps the data trustworthy.

## 3. Scope

**In scope:**

- Pilot area: Ilam and Jhapa districts only (decided 25 Nov 2026). Other districts and places outside the two borders are refused.
- Approved crops: tomato, potato, cauliflower, cabbage and green beans. Tomato is being finished first (decided 2 Dec 2026); the other four stay in the project for later.
- Languages: English and Nepali (the Nepali is a first draft and needs a Nepali speaker to review it).
- One app built with Flutter for Android, iOS and web (approved by the supervisor on 2 Dec 2026).

**Out of scope, on purpose:**

- Moving money. Payments are written records only.
- SMS delivery, HTTPS hosting, a release-ready app store build. Not built; must not be shown as working.
- Medical-style diagnosis of plant disease. The leaf scan only gives hints.
- Any agronomy numbers (doses, yields, prices) that we made up ourselves.

## 4. Users

**Farmer**
A small vegetable grower in Ilam or Jhapa. Uses a basic Android phone, may prefer Nepali.
Wants: to sell at a fair price, to know today's market price, simple growing advice.

**Buyer (shop owner or trader)**
Buys vegetables to resell or use. Wants: to find fresh produce nearby and order it easily.

**Admin**
The project team / operator. Keeps users, prices and guidance correct, settles problems.
Admin accounts cannot be made through sign-up; only with a script on the server.

## 5. Features (requirements)

### 5.1 Accounts and sign-in  `[Baseline; Implemented; Tested]`

- Farmers and buyers sign up with name, phone number, password and role.
- Login with phone number and password.
- Admin can suspend and reactivate users.

**Extra security** `[Proposed; Implemented]`

- Emailed 6-digit code at sign-up, forgot password, change phone number, add email. Real email tested 2 Dec 2026 (a forgot-password code arrived in a real Gmail inbox).
- "Keep me logged in".
- Too many wrong passwords blocks login for a while.

### 5.2 Harvest listings  `[Baseline; Implemented; Tested]`

- Farmer creates a listing: crop, quantity, unit (kg, crate, quintal), asking price, harvest location.
- Farmer can pause or close a listing.
- Buyers browse active listings.
- Up to 3 crop photos per listing. `[Proposed; Implemented; smoke test]`

### 5.3 Market prices  `[Baseline; Implemented; Tested]`

- Show daily Kalimati wholesale prices for the approved crops, each variety with its own price.
- Every price screen says these are Kalimati wholesale reference prices, not farm-gate prices.
- Prices are read automatically from Kalimati's public website, slowly (Kalimati has no API).
- Old prices are marked "stale" after 48 hours.
- Price agent that fills missed days and backs off if Kalimati refuses. `[Proposed; Implemented, switched on 3 Dec 2026]`
- Admin can enter a price by hand.

### 5.4 Map and distance  `[Baseline; Implemented; Tested]`

- Map of farms, listings and shops inside Ilam and Jhapa (OpenStreetMap, satellite view).
- Straight-line distance and road distance with driving time (OSRM).
- "Near me" search for buyers.
- Privacy: locations shown to others are rounded to about 1 km unless the farmer chose to share the exact spot. Nearby shop searches never show phone numbers.

### 5.5 Orders, payments and ratings  `[Proposed; Implemented; Tested by hand 24 Nov 2026]`

- Buyer requests a quantity from a listing. Stock is reserved at once.
- Farmer accepts or rejects. Either side can cancel under set rules.
- At delivery the farmer types the buyer's 6-digit handover code.
- Buyer confirms or disputes the delivery. Admin settles disputes.
- Payments (cash, bank transfer, eSewa, Khalti, other) are recorded and confirmed by the person who received the money. No money moves through the app.
- Order completes by itself when delivery is confirmed and payments cover the amount.
- Farmer rates the buyer after the order.
- Updates list (bell) tells each side what the other side did. In-app only.

### 5.6 Crop guidance and input calculator  `[Proposed; Implemented]`

- Guidance by zone (Terai, mid-hills, high hills): planting months, varieties, spacing, seed and fertilizer.
- Numbers come ONLY from the Koshi Province Agriculture Diary 2083, with page numbers.
- Rows load as drafts. An admin checks each row against the book and then publishes it. Farmers only see published rows. Empty cells stay empty.
- Input calculator: amounts for the farmer's land size (ropani, aana, bigha, kattha, hectare).
- Tomato disease and pest guide from the same book, with medicines checked against Nepal's registered and banned pesticide lists.

**Status:** the book rows are loaded but NOT yet checked or published.

### 5.7 Input shops and input requests  `[Proposed; Implemented]`

- Admin keeps a directory of input shops (seed, fertilizer, compost).
- Farmer can request inputs from a shop. Shops have no accounts, so the admin passes the request on by phone and updates its status.

### 5.8 Crop problem report  `[Proposed; Implemented]`

- Farmer reports a crop problem with text and a photo. Admin reviews and answers.

### 5.9 Leaf scan  `[Proposed; Implemented; partly tested]`

- Farmer takes a leaf photo (camera only after the farmer taps Allow) or picks one from the gallery.
- The app returns the likely problem with a confidence level and the words "hint only, not a diagnosis".
- Photos are processed in memory and never stored.

**Status:** models trained and running in the server. A tomato-only model scored 44% on photos from places it never saw. No real leaf from Ilam or Jhapa has been scanned yet.

### 5.10 Admin  `[Baseline; Implemented; Tested]`

- Manage users, prices, reports, guidance, shops, disputes.
- Every admin action on money, deliveries or ratings is written to an activity log.

---

## 6. Quality requirements (non-functional)

| Area | Requirement |
|------|-------------|
| Easy to use | Big buttons, bottom menu with 5 tabs per role, works at phone size, English and Nepali. |
| Honest data | No invented numbers. Prices always labelled as Kalimati wholesale. Scan always labelled as a hint. |
| Privacy | Rounded locations, phone numbers shown only after an order is accepted, scan photos not kept, codes never printed or logged. |
| Security | Passwords stored as scrypt hashes, signed login tokens, roles read from the database, limits on wrong passwords and on code requests. |
| Correct money | Money stored as whole paisa, never as decimals. |
| Polite to others | Kalimati read at least 20 seconds apart; public map and route servers used lightly. |
| Testable | Business rules kept in plain Python files with unit tests. |

## 7. Success measures

- A farmer can create a listing, receive an order and complete it with a payment record and a rating. (Done in a browser at phone size, 24 Nov 2026.)
- Prices on screen match Kalimati's public page for the same day. (Agent's test visit matched, 3 Dec 2026.)
- All automated tests pass, and the end-to-end smoke test passes against the real database.
- Farmers in the pilot area can use it on their own phones. **(Pending: not yet tried on a real farmer's phone.)**

## 8. Open questions and risks

- Supervisor approval is still needed for every Proposed item (see [SUPERVISOR_APPROVAL_LIST.md](SUPERVISOR_APPROVAL_LIST.md)).
- Kalimati has not given written permission for automatic reading.
- Scan training photos are mostly from Bangladesh, Sri Lanka and labs; real accuracy in Ilam will be lower.
- Nepali text needs review by a Nepali speaker.
- Crate size is still undecided.
- The app needs HTTPS hosting before a real phone release.
