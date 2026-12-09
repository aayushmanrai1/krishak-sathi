# How to run Krishak Sathi on Android Studio and on phones (for the defence)

Written 27 Nov 2026. Commands are in grey boxes: copy them with the copy button and paste into **Terminal** on the Mac.

**Always first:** the Mac must be connected to the internet, and the database must let it in:

```bash
cd "/Users/AayushManRai/Krishak sathi/1_backend_server" && .venv/bin/python -m app.scripts.check_db
```

If it says the IP is not allowed: MongoDB Atlas → Network Access → Add IP Address → type the address it printed.

---

## A. Android Studio, on the emulator (a phone on the Mac screen)

1. Start the server and the web app:

   ```bash
   bash "/Users/AayushManRai/Krishak sathi/start_krishak.sh"
   ```

2. **First time only, the Flutter plugin** (without it Android Studio cannot run the app: no `main.dart`, Run greyed
   out; it was missing on 27 Nov 2026): Android Studio → **Settings** (⌘ ,) → **Plugins** → **Marketplace** → search
   **Flutter** → **Install** (it adds Dart too) → **Restart IDE**. Then **Settings → Languages & Frameworks → Flutter →
   Flutter SDK path** = `/opt/homebrew/share/flutter` → OK.
3. Open **Android Studio** → **Open** → choose the folder `Krishak sathi/2_mobile_app_flutter` (not the whole
   `Krishak sathi` folder) → **Open** → **Trust Project**. (The folder was renamed on 27 Nov 2026; remove the old
   "flutter_app" entry from the Recent list.)
4. Top right → **Device Manager** → press ▶ next to **Pixel_10_Pro_XL**. Wait until the phone shows its home screen.
5. In the top toolbar, choose the device **Pixel 10 Pro XL**, choose `main.dart`, press the green **Run ▶**.
   The first run takes a few minutes. The emulator finds the Mac's server by itself (address `10.0.2.2:8000`).
6. Log in. The login code is shown by:

   ```bash
   bash "/Users/AayushManRai/Krishak sathi/phone_test.sh" codes
   ```

Same thing from Terminal instead of Android Studio (works even without the plugin; tested 27 Nov 2026, the login screen
opened on the Pixel emulator):

```bash
flutter emulators --launch Pixel_10_Pro_XL
```

```bash
cd "/Users/AayushManRai/Krishak sathi/2_mobile_app_flutter" && flutter run
```

(In the running app press `r` to reload after a change, `q` to quit.)

---

## B. Your own Android phone with a USB cable (the real app installed)

1. On the phone: **Settings → About phone → tap "Build number" 7 times** → Developer options are on.
   Then **Settings → Developer options → USB debugging → On**.
2. Connect the phone to the Mac with a USB cable; on the phone tap **Allow** (USB debugging).
3. Phone and Mac on the **same Wi-Fi**. Start the server for phones (it listens on the Wi-Fi, not only on the Mac):

   ```bash
   bash "/Users/AayushManRai/Krishak sathi/phone_test.sh" start
   ```

4. Find the Mac's Wi-Fi address (for example `192.168.18.106`):

   ```bash
   ipconfig getifaddr en0
   ```

5. Run the app on the phone, with that address (this command fills it in by itself):

   ```bash
   cd "/Users/AayushManRai/Krishak sathi/2_mobile_app_flutter" && flutter run --dart-define=KRISHAK_API=http://$(ipconfig getifaddr en0):8000
   ```

   In **Android Studio** instead: choose your phone in the device list → **Run → Edit Configurations… → Additional run
   args** → paste `--dart-define=KRISHAK_API=http://192.168.18.106:8000` (your address) → **Run ▶**.
6. The installed app can use **My location** (it asks permission) and the camera, without https.

---

## C. Other people's phones (the professor's phone), quickest way: the browser link

Works on **any phone, Android or iPhone**, nothing to install.

1. On the Mac:

   ```bash
   bash "/Users/AayushManRai/Krishak sathi/phone_test.sh" start
   ```

2. It prints a link like `https://192.168.18.106:5443`. The phone must be on the **same Wi-Fi** as the Mac.
3. On the phone, open **Chrome or Safari** and type that link.
4. The phone warns "Your connection is not private" (it is a test certificate made on the Mac, expected):
   - **Android Chrome:** Advanced → Proceed to 192.168.…
   - **iPhone Safari:** Show Details → visit this website → Visit Website.
5. Log in or sign up. Codes appear with:

   ```bash
   bash "/Users/AayushManRai/Krishak sathi/phone_test.sh" codes
   ```

6. **My location:** allow it when asked. iPhone: Settings → Privacy & Security → Location Services → Safari Websites →
   While Using.

---

## D. Other Android phones, the installed app (APK file)

1. Phone and Mac on the same Wi-Fi; on the Mac:

   ```bash
   bash "/Users/AayushManRai/Krishak sathi/phone_test.sh" start
   ```

2. Make the app file with the Mac's current address (about 5 minutes the first time):

   ```bash
   cd "/Users/AayushManRai/Krishak sathi/2_mobile_app_flutter" && flutter build apk --debug --dart-define=KRISHAK_API=http://$(ipconfig getifaddr en0):8000
   ```

3. Open the folder with the file:

   ```bash
   open "/Users/AayushManRai/Krishak sathi/2_mobile_app_flutter/build/app/outputs/flutter-apk/"
   ```

4. Send `app-debug.apk` to the phone (WhatsApp, Google Drive, email or USB cable).
5. On the phone open the file → allow **"Install unknown apps"** for that app when asked → **Install** → **Open**.
6. If the Mac's Wi-Fi address changes, build and send the file again (the address is inside the app).

This is a **test build** (debug). A signed release for the Play Store and a public server with real https are not built
yet (Pending).

---

## If something goes wrong

| Problem | What to do |
|---|---|
| App says it cannot reach the server | Phone and Mac on the same Wi-Fi? Run `phone_test.sh start` again; check the address with `ipconfig getifaddr en0`. |
| College Wi-Fi blocks phones from reaching the Mac | Turn on your phone's **hotspot**, connect the Mac and the other phones to it, run `phone_test.sh start` again, and add the new public IP in Atlas (`check_db` shows it). |
| Login fails / "database not reachable" | Run `check_db` (top of this page) and add the IP in Atlas → Network Access. |
| Login code | `bash phone_test.sh codes` (real emails need the Gmail app password, not set up yet). |
| Android Studio cannot see the phone | Unplug and plug in again, tap **Allow** on the phone; run `flutter devices` to check. |
| Phone browser shows an old screen | Close the tab and open the link again (the app also updates itself). |
| Stop everything after the demo | `bash phone_test.sh stop` and `bash stop_krishak.sh` |

Not possible yet: **iPhone installed app** (Xcode is missing the iOS platform). iPhones use way C (browser link).
