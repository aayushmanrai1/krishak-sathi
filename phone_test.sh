#!/bin/bash
# Test the Flutter web app on phones (iPhone, Android, tablet) over the same Wi-Fi as this Mac.
#
#   bash phone_test.sh start   finds this Mac's Wi-Fi address, (re)starts the backend on port 8000,
#                              the secure link on port 5443 (https) and the old plain link on port 5050,
#                              which now sends phones to the secure link,
#                              and prints the links for the phones
#   bash phone_test.sh codes   shows sign-up / login codes as they arrive (Ctrl + C to stop watching)
#   bash phone_test.sh stop    stops all three
#
# Why https: phone browsers give "My location" only to https pages. The https link uses a test certificate made on
# this Mac (logs/phone_https/, never commit it), so each phone shows a warning once; that is expected for a test.
#
# Run "start" again whenever the Mac joins another Wi-Fi network: it picks up the new address itself.
# Logs: logs/backend.log and logs/web.log. Status: Proposed testing aid, added 24 Nov 2026.

ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="$ROOT/1_backend_server/.venv/bin/python"
WEB="$ROOT/2_mobile_app_flutter/build/web"
LOGS="$ROOT/logs"
CERTS="$LOGS/phone_https"
mkdir -p "$LOGS"

make_cert() {  # test certificate for this Wi-Fi address; made again when the address changes
  mkdir -p "$CERTS"
  if [ -f "$CERTS/cert.pem" ] && [ "$(cat "$CERTS/ip.txt" 2>/dev/null)" = "$1" ]; then return 0; fi
  echo "Making a test certificate for $1 (for the https link)..."
  /usr/bin/openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 365 \
    -keyout "$CERTS/key.pem" -out "$CERTS/cert.pem" -subj "/CN=Krishak Sathi phone test" \
    -addext "subjectAltName=IP:$1,DNS:localhost,IP:127.0.0.1" -addext "extendedKeyUsage=serverAuth" 2>/dev/null || return 1
  chmod 600 "$CERTS/key.pem"
  echo "$1" > "$CERTS/ip.txt"
}

stop_port() {  # stop whatever is listening on this port
  local pids
  pids=$(lsof -ti tcp:"$1" -sTCP:LISTEN)
  [ -n "$pids" ] && kill $pids 2>/dev/null
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    lsof -ti tcp:"$1" -sTCP:LISTEN >/dev/null || return 0
    sleep 0.5
  done
  echo "Port $1 is still busy. Close the program using it and try again."; exit 1
}

wifi_ip() {  # Wi-Fi first, then any other network
  ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null
}

case "$1" in
  start)
    IP=$(wifi_ip)
    if [ -z "$IP" ]; then echo "This Mac is not connected to Wi-Fi. Connect it and run this again."; exit 1; fi

    # Build when there is no build yet, or when the app's code or texts changed since the last build.
    if [ ! -f "$WEB/main.dart.js" ] || [ -n "$(find "$ROOT/2_mobile_app_flutter/lib" "$ROOT/2_mobile_app_flutter/pubspec.yaml" "$ROOT/2_mobile_app_flutter/web" \
        -newer "$WEB/main.dart.js" -type f 2>/dev/null | head -1)" ]; then
      echo "Building the web app (about 1-2 minutes)..."
      # The version number lets an open phone tab notice the new app and load it (lib/app_update.dart).
      STAMP="$(date +%Y%m%d%H%M%S)"
      (cd "$ROOT/2_mobile_app_flutter" && flutter build web --release --dart-define=KRISHAK_BUILD="$STAMP") || exit 1
      echo "$STAMP" > "$WEB/version.txt"
    fi

    make_cert "$IP" || { echo "Could not make the test certificate (openssl)."; exit 1; }

    echo "Stopping old servers on ports 8000, 5050 and 5443 (if any)..."
    stop_port 8000
    stop_port 5050
    stop_port 5443

    echo "Starting the backend for http://$IP:5050 ..."
    (cd "$ROOT/1_backend_server" && CORS_ORIGINS="http://localhost:5050,http://$IP:5050" \
      PRICE_AGENT=true nohup "$PY" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 >> "$LOGS/backend.log" 2>&1 &)
    echo "Starting the plain link (it sends phones to the secure link)..."
    # Phones that open http://$IP:5050 (an old bookmark) are sent to https://$IP:5443, where "My location" works.
    # This Mac (localhost) still gets the app over http there.
    (cd "$ROOT/1_backend_server" && nohup "$PY" -m app.scripts.phone_link 5050 "$WEB" "$IP" >> "$LOGS/web.log" 2>&1 &)
    echo "Starting the secure (https) link..."
    # Same backend code, also handing out the web app (SERVE_WEB_DIR), so the page and the API share one address.
    # PRICE_COLLECT_EVERY_HOURS=0 and no PRICE_AGENT: the backend on port 8000 already runs the price agent.
    (cd "$ROOT/1_backend_server" && SERVE_WEB_DIR="$WEB" PRICE_COLLECT_EVERY_HOURS=0 CORS_ORIGINS="https://$IP:5443" \
      nohup "$PY" -m uvicorn app.main:app --host 0.0.0.0 --port 5443 \
      --ssl-keyfile "$CERTS/key.pem" --ssl-certfile "$CERTS/cert.pem" >> "$LOGS/backend.log" 2>&1 &)

    for _ in $(seq 1 30); do
      curl -s -o /dev/null -m 2 "http://$IP:8000/api/prices/latest" && break
      sleep 1
    done
    if ! curl -s -o /dev/null -m 3 "http://$IP:8000/api/prices/latest"; then
      echo "The backend did not start. Last lines of logs/backend.log:"; tail -15 "$LOGS/backend.log"; exit 1
    fi
    if ! curl -s -o /dev/null -m 3 "http://$IP:5050/"; then
      echo "The web app did not start. Last lines of logs/web.log:"; tail -15 "$LOGS/web.log"; exit 1
    fi
    for _ in $(seq 1 20); do
      curl -sk -o /dev/null -m 2 "https://$IP:5443/health" && break
      sleep 1
    done
    if ! curl -sk -o /dev/null -m 3 "https://$IP:5443/"; then
      echo "The https link did not start. Last lines of logs/backend.log:"; tail -15 "$LOGS/backend.log"; exit 1
    fi

    echo
    echo "Ready. On each phone, join the same Wi-Fi and open in Safari or Chrome:"
    echo
    echo "    https://$IP:5443     (use this one: \"My location\" works here)"
    echo
    echo "The first time, the phone warns that the connection is not private (it is a test certificate made"
    echo "on this Mac). Android Chrome: tap Advanced, then Proceed. iPhone Safari: tap Show Details, then"
    echo "visit this website. Then allow location when the app asks."
    echo
    echo "The old link http://$IP:5050 now opens the secure link by itself."
    echo
    echo "Sign-up / login codes:  bash phone_test.sh codes"
    echo "Stop everything:        bash phone_test.sh stop"
    echo "(If macOS asks whether Python may accept incoming connections, click Allow.)"
    ;;

  codes)
    echo "Showing the last codes, then new ones as they arrive (Ctrl + C to stop watching)."
    echo "A code works for 10 minutes, and only the newest code for each email works."
    echo
    grep "DEV MODE" "$LOGS/backend.log" | tail -5
    tail -n 0 -F "$LOGS/backend.log" | grep --line-buffered "DEV MODE"
    ;;

  stop)
    stop_port 8000
    stop_port 5050
    stop_port 5443
    echo "Stopped. (To use the app on this Mac only: bash start_krishak.sh)"
    ;;

  *)
    echo "Use: bash phone_test.sh start | codes | stop"
    ;;
esac
