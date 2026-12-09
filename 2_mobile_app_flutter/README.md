# Krishak Sathi: Flutter app (Android, iOS, web)

Status: **the only app.** The supervisor approved Flutter on **2 Dec 2026** (supervisor list item 11; approval reported by the student, to be recorded in writing) and the Streamlit app was removed the same day. **Implemented:** every screen of the old Streamlit app exists here (24 Nov 2026). It uses the FastAPI backend (`../1_backend_server`). On a Mac, `bash start_krishak.sh` builds the web version and serves it with the backend on http://localhost:8000.

Backend change made for this app: `app/main.py` CORS now also allows `PUT` and `DELETE` (the web version deletes listing photos and saves crop guidance). Only matters when `CORS_ORIGINS` is set.

## What is built and how it was tested

"Emulator" = Android emulator (Pixel 10 Pro XL), "web" = the Flutter web version in a browser at 768 px (tablet) and 1280 px (computer) wide. Both against the real backend and Atlas on **24 Nov 2026**, with test accounts that were deleted afterwards. "Widget test" = `flutter test` with a pretend backend.

| Part | Implemented | Tested |
|---|---|---|
| Language choice, login (password + emailed code), keep me logged in, log out. Show/hide password eye on every password box (24 Nov 2026) | yes | emulator, web, widget test |
| Sign-up with emailed code, forgot password | yes | widget test only (screens open and send the code request). Not finished with a real email code. |
| Farmer home (price card, updates bell, recent order, payments to receive) | yes | emulator, web |
| Updates list (marks them seen) | yes | emulator |
| Sell: my listings, add harvest (form → check → publish), edit, pause/close, photos (camera or gallery, shrunk to ≤ 240 KB) | yes | web (publish), emulator (camera photo upload, shown to the buyer) |
| Buyer Browse: all harvests with filters, Near me with map (OpenStreetMap), straight-line and road distance | yes | web (map, pins), emulator (map, road distance) |
| Ordering, accept/reject/cancel, handover code, record delivery, confirm/dispute delivery | yes | web (full order KS1047: order → accept → code → delivery → buyer confirms). Handover screens made clearer on 24 Nov 2026 (6-number box, 3-step help, not the order number): widget test only |
| Payments: record, confirm/reject, Pay tab | yes | web (buyer recorded Rs 200 cash, farmer confirmed → Completed, fully paid) |
| Ratings and reputation | yes | web (rated), emulator (rating again on another device closes the form with "You have already rated this order") |
| Input requests (25 Nov 2026, Proposed item 12): ask a shop for seed/compost from Guide → Input shops, see the status, call the shop; admin passes them on (More → Input requests) | yes | widget test; web at 375 px with test accounts (farmer sent IN1005, admin marked it passed to shop), deleted afterwards |
| Guide by zone (25 Nov 2026): My farm (map picker, height lookup, zone), plant now / coming up, crop pages with the book's rows and a 12-month planting strip, calculator by ropani/aana/bigha/kattha/hectare → request the inputs from a shop, photo on a crop report, scan result → guide / ask an expert; admin book table (checked/published, CSV import), ready answers for reports, input-shop CSV import (`lib/features/guide/zone_guide.dart`) | yes | widget tests; web at 375 px with test accounts and test rows (deleted afterwards) |
| Guide: crop guides, input calculator, input shops, report a problem, my reports | yes | web and emulator (screens open; guides correctly say "Not published yet"). Report a problem not sent. Calculator by widget test. |
| Leaf scan (asks before turning the camera on; hints with confidence) | yes | emulator (camera photo → server answered; not a leaf, so "the app cannot tell") |
| Market prices: market summary (crops up/down/same), crop cards, one crop in focus with a touchable trend chart (1 week to 2 months), colour-coded crop table, all Kalimati items as a table. Redesigned 24 Nov 2026 after user testing (ideas from the ShareHub app) | yes | widget test; web at 375 px against the real backend (demo prices) |
| Profile: change phone / add email with a code, shop location (buyers), language, log out | yes | web (Nepali switch, logout). Phone/email change not tried with a real code. |
| Admin: home, users (suspend/reactivate with a reason), crop reports, orders needing attention, crop guidance form, input shop directory, activity log, prices (+ enter a price by hand) | yes | web (suspend + reactivate a test user, both in the activity log with reasons), emulator (home, users). Guidance form opened, not saved (no invented numbers). Manual price not saved. |
| Responsive layout | yes | see below |
| Visual redesign (24 Nov 2026, late evening): drawn vegetable pictures instead of emojis, softer cards and shadows, green headers, new login and language screens, shortcut tiles, new listing and order cards | yes | web at 375, 768 and 1280 px with test accounts (deleted afterwards); widget tests. Not yet on a real phone |
| Refresh button in the title bar of list screens (pull-to-refresh only works with a finger) | yes | web (admin home reloaded all 3 calls), widget test |
| Tomato diseases and pests from the Krishi Diary 2083 (2 Dec 2026, Proposed item 15): crop page → Diseases and pests (book) → one disease or pest with symptoms, cause, harm, care, medicines with the dose exactly as printed, page, WHO hazard class and Nepal registration; scan result → What the book says; admin: More → Crop guidance → Diseases (book): load the book rows, Checked, Published (`lib/features/guide/problem_screens.dart`) | yes | 3 widget tests (farmer list and detail, held Bt dose not shown; unpublished advice refused; admin load/check/publish). Backend side passed the smoke test against Atlas (2 Dec 2026). Web at 800 px with the student's admin account and the real rows (2 Dec 2026): Diseases (book) tab, held Bt dose, T8 page, empty reader list; nothing switched on. Farmer/buyer accounts, Nepali and a real phone not yet. The scan → book link has no test yet. |

Screen text lives in `tool/texts/i18n*.py` (English and Nepali; moved from the Streamlit app on 2 Dec 2026). The Nepali is a first draft and needs review by a Nepali speaker. New Flutter-only texts (24 Nov): `take_photo`, `price_dashboard_tab`, `price_all_items_tab`, `refresh`, `scan_consent_app_1`, and after user testing `pd_*` (price screen), `ho_*` (handover help), `pw_show`, `pw_hide`.

### Responsive layout
- Phone (narrower than 600 px): bottom menu, one column, forms open as sheets from the bottom.
- Tablet (600 px and wider): two columns of cards, forms open as dialogs.
- Computer (840 px and wider): a side menu instead of the bottom menu; from 1200 px the side menu shows labels and the app name. Up to three columns of cards; content stops at 1100 px wide so lines don't get too long.
- Code: `lib/widgets/ui.dart` (`Bp`, `KsBody`, `KsGrid`) and `lib/router.dart` (`_TabShell`).

## Run it

Start the backend first (`bash start_krishak.sh` in the main folder, or see `1_backend_server/README.md`). Then:

```bash
cd "/Users/AayushManRai/Krishak sathi/2_mobile_app_flutter"
flutter pub get
flutter run
```

`flutter run` asks which device to use. Where the app looks for the backend:

| Device | Backend address used | Extra step |
|---|---|---|
| iPhone simulator | `http://127.0.0.1:8000` | none |
| Android emulator | `http://10.0.2.2:8000` (the emulator's name for your Mac) | Run `flutter doctor --android-licenses` once, and create an emulator in Android Studio |
| Real phone on the same Wi-Fi | your Mac's Wi-Fi address | `flutter run --dart-define=KRISHAK_API=http://192.168.x.x:8000` and start the backend with `--host 0.0.0.0` |
| Real iPhone | your Mac's Wi-Fi address | Developer Mode on the iPhone, a signing Team in Xcode, then the same `--dart-define` as a real Android phone. `ios/Runner/Info.plist` allows plain `http://` to local addresses only (`NSAllowsLocalNetworking`, added 24 Nov 2026, not yet tried on a real iPhone). |
| Web | `http://127.0.0.1:8000` | Add `CORS_ORIGINS=http://localhost:5050` to `1_backend_server/.env`, restart the backend, then `flutter run -d chrome --web-port 5050`. Or use the two preview servers in `.claude/launch.json` (backend on 8001). |

### Testing on several phones over Wi-Fi (no cable)
From the main folder: `bash phone_test.sh start`. It finds the Mac's current Wi-Fi address, restarts the backend and serves the web app, then prints a link like `http://192.168.x.x:5050` to open on each phone. `bash phone_test.sh codes` shows sign-up/login codes, `bash phone_test.sh stop` stops it. Run `start` again after changing Wi-Fi. The web app finds the backend at the address it was opened from (`lib/config.dart`), so it does not need rebuilding when the address changes; rebuild with `flutter build web --release` only after changing the app's code. The live camera view does not work over plain `http` (the photo picker does).

Plain `http://` is allowed only in debug builds on Android. A real release needs the backend on `https://`.

## Tests

```bash
flutter analyze
flutter test
```
Result on 25 Nov 2026 (evening): `No issues found!` and **36 tests passed**: text tables, backend error messages, language → login → code → home → logout, wrong password and the sign-up / forgot links, sign-up sends a code, farmer flow (listings, accept an order, Refresh button, logout), rating an already-rated order, guide calculator and scan, buyer order + handover code, admin suspend with a reason + order monitor, language change keeps the screen, side menu on a wide screen vs bottom menu on a phone, Nepal time, input calculator maths, photo shrinking, column counts, the Nepali font is bundled and used on the web, the handover box takes 6 numbers only and explains the steps, the price screen's summary/table/crop choice, the password eye, every vegetable picture draws, an input request is sent and passed on, the login token moves into secure storage.

## Files

```
lib/
  main.dart                  start: picks the router for the current stage (language → login → role app)
  router.dart                one router per stage; the logged-in one has a menu (bottom bar or side rail) with its own Back history per tab
  navigation/screens.dart    which screens each role has and which tab they belong to
  config.dart                backend address (KRISHAK_API)
  theme.dart                 colours, shadows and the look of buttons, boxes, menus
  i18n/texts.g.dart          all screen text, English + Nepali. GENERATED from tool/texts/: run  python3 tool/export_strings.py
  i18n/strings.dart          text only the Flutter app needs, and tr()
  api/api_client.dart        calls to the backend, error messages, suspended / logged-out handling
  state/app_state.dart       language and who is logged in
  state/remember_store.dart  where the 'keep me logged in' token is kept (secure storage on phones)
  features/auth/             language, login, sign-up, forgot password
  features/home/             home for each role, updates
  features/listings/         browse, my listings, add/edit harvest, order form
  features/orders/           orders, handover code, delivery, ratings, payments, Pay tab
  features/shop/             map, Near me, nearby shops, my shop
  features/prices/           price dashboard + chart, all items, admin prices
  features/guide/            guides, calculator, input shops, crop reports, leaf scan
  features/admin/            admin users, reports, orders monitor, guidance, shops, activity, More
  features/profile/          profile
  widgets/ui.dart            responsive layout pieces, loading + Refresh, dialogs, money/time helpers
  widgets/common.dart        page frame with optional Refresh button, error + retry
  widgets/ks_widgets.dart    chips, note boxes, green header, logo mark, rows
  widgets/veg_art.dart       drawn pictures of the five crops (no picture files)
  widgets/photo_pick.dart    camera/gallery photo, shrunk to a small JPEG
assets/fonts/                Nepali font (Noto Sans Devanagari) + its licence
assets/icon/                 app icon pictures
tool/export_strings.py       copies tool/texts/i18n*.py into lib/i18n/texts.g.dart (checks both languages first)
tool/make_icon.py            draws the app icon
test/                        the tests above
```

Packages added on 24 Nov 2026: `image_picker` (camera/gallery), `image` (shrink photos), `flutter_map` + `latlong2` (map), and for development only `flutter_launcher_icons` (makes the app icons). On 25 Nov 2026: `url_launcher` ("Call the shop") and `flutter_secure_storage` (login token). iOS camera/photo permission texts are in `ios/Runner/Info.plist`. Later on 25 Nov 2026: `geolocator` ("My location" on the maps; Android location permissions in `android/app/src/main/AndroidManifest.xml`, iOS reason text in `Info.plist`). Map screens are in `lib/features/map/` (`map_picker.dart`: full-screen place picker and the place box used in forms; `map_screen.dart`: the Map screen and the home map card). Status: Proposed, Implemented, widget tests and browser check; not yet on a real phone.

### Nepali font and app icon (24 Nov 2026)
- `assets/fonts/`: **Noto Sans Devanagari** Regular and Bold from the official Noto project (github.com/notofonts), SIL Open Font License (`NotoSansDevanagari-OFL.txt`, which must stay next to the fonts). On the **web**, `lib/theme.dart` uses it whenever the normal font has no Nepali letters, so Nepali shows at once and offline instead of boxes. Phones keep their own Nepali font (naming a font on Android would also change the English letters). Adds about 0.5 MB to the app.
- `assets/icon/`: the app icon, a white leaf (the Material "eco" icon from the language screen, Apache 2.0) on the app green. `tool/make_icon.py` draws it; `dart run flutter_launcher_icons` copies it into every Android, iOS and web size (settings at the end of `pubspec.yaml`). The Android start screen shows this icon instead of the Flutter logo.

## Testing on the Android emulator

1. Start the backend: `bash start_krishak.sh` in the main folder.
2. Start the emulator: Android Studio → Device Manager → ▶ next to the device.
3. In this folder: `flutter run` and pick the emulator.

Tips:
- The **Pixel 10 Pro XL** emulator (3 GB memory) became too slow after about 15 minutes on 24 Nov. A device with 4 GB or more is smoother.
- The first Android build takes about 2 minutes. Debug builds start slowly (5 to 10 seconds on the Flutter logo); that is normal.
- The emulator's camera shows a pretend room, which is enough to test photo upload and the scan request, not the scan's accuracy.

## Known limits

- Not tried on a real phone or on iOS. Release (signed) Android build not made.
- The visual redesign was checked in a browser only; check it on a real phone, especially small ones (320 px wide) and Nepali text.
- Map tiles come from openstreetmap.org and need internet. Heavy use needs your own tile server or a paid provider (OpenStreetMap's usage policy).
- Backend error messages are in English only, so they stay English in Nepali mode.
- "My location" in a phone **browser** works only on an https link (or localhost). `bash phone_test.sh start` prints an https link (port 5443) with a test certificate: the phone warns once, then location works there. The old plain link (port 5050) now sends phones to the https link by itself (`1_backend_server/app/scripts/phone_link.py`). The installed Android/iPhone app asks for location permission and needs no https.
- Maps: satellite photos by default (Esri World Imagery; switch to the street map with the round button), only Ilam and Jhapa (border drawn from `lib/features/map/pilot_area.g.dart`, made by `python3 tool/export_pilot_area.py`).
- "Keep me logged in": on Android and iPhone the token is in the phone's secure storage (`flutter_secure_storage`, `lib/state/remember_store.dart`, 25 Nov 2026); on the web it stays in the browser's storage.
- The iOS build needs the iOS 26.5 platform in Xcode (Xcode → Settings → Components). On 25 Nov 2026 `flutter build ios --simulator` stopped because it was missing; the Android debug build worked.
- The app remembers "you rated this order" only until you log out or close it; after that it shows "Rate" again and the backend answers "already rated".
- Prices can be seen without logging in (the backend's price list is public). Remove this button if your supervisor prefers login first.
