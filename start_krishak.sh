#!/bin/bash
# Starts Krishak Sathi on this Mac in the background. Run:  bash start_krishak.sh
# One server on port 8000 gives both the backend (API) and the Flutter web app: open http://localhost:8000.
# It first builds the web app when the app's code or texts changed since the last build (about 1-2 minutes).
# It keeps running even if you close this Terminal tab. Stop it with:  bash stop_krishak.sh
# Log: logs/backend.log (look there, or send it to Claude, if something fails).
# For phones on the same Wi-Fi, use  bash phone_test.sh start  instead.
# Changed 3 Dec 2026: Kalimati prices come from the price agent (PRICE_AGENT=true) instead of the 6-hour loop.
# Changed 2 Dec 2026: the Streamlit app (port 8501) was removed after the supervisor approved Flutter as the only app.
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="$ROOT/1_backend_server/.venv/bin/python"
APP="$ROOT/2_mobile_app_flutter"
WEB="$APP/build/web"
mkdir -p "$ROOT/logs"

if [ ! -x "$PY" ]; then
  echo "Cannot find $PY"; echo "The backend .venv is missing. Tell Claude."; exit 1
fi

# Build when there is no build yet, or when the app's code or texts changed since the last build.
if [ ! -f "$WEB/main.dart.js" ] || [ -n "$(find "$APP/lib" "$APP/pubspec.yaml" "$APP/web" -newer "$WEB/main.dart.js" -type f 2>/dev/null | head -1)" ]; then
  if ! command -v flutter >/dev/null; then
    echo "Flutter is not installed (or not on the PATH), so the app cannot be built. Tell Claude."; exit 1
  fi
  echo "Building the web app (about 1-2 minutes)..."
  # The version number lets an open browser tab notice the new app and load it (lib/app_update.dart).
  STAMP="$(date +%Y%m%d%H%M%S)"
  (cd "$APP" && flutter build web --release --dart-define=KRISHAK_BUILD="$STAMP") || { echo "The web app did not build (see above)."; exit 1; }
  echo "$STAMP" > "$WEB/version.txt"
fi

# stop anything left over on port 8000
lsof -ti :8000 | xargs kill 2>/dev/null
sleep 1

echo "Starting Krishak Sathi ..."
cd "$ROOT/1_backend_server" || exit 1
SERVE_WEB_DIR="$WEB" PRICE_AGENT=true nohup "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  > "$ROOT/logs/backend.log" 2>&1 &
disown

ok=""
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/health)
  if [ "$code" = "200" ]; then ok=yes; break; fi
  sleep 1
done
if [ -z "$ok" ]; then
  echo "The backend did not start. Last lines of logs/backend.log:"
  tail -n 25 "$ROOT/logs/backend.log"
  exit 1
fi
code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/)
if [ "$code" != "200" ]; then
  echo "The backend runs, but the app page did not load (answer $code). Last lines of logs/backend.log:"
  tail -n 25 "$ROOT/logs/backend.log"
  exit 1
fi
echo "Done. Opening http://localhost:8000"
[ -z "$KRISHAK_NO_OPEN" ] && open http://localhost:8000 2>/dev/null
echo "(To stop it later:  bash \"$ROOT/stop_krishak.sh\")"
