"""The old plain phone link for phone_test.sh (http://(Mac's Wi-Fi address):5050).

Phones that open it are sent to the secure link https://(same address):5443, where phone browsers allow "My location"
(they never give the location to a plain http page). A short page first explains the one-time "not private" warning.
On this Mac itself (localhost) the web app is still served here over http, because a browser on the same computer
allows the location on localhost.

    .venv/bin/python -m app.scripts.phone_link 5050 ../2_mobile_app_flutter/build/web 192.168.18.80

Status: Proposed testing aid (26 Nov 2026), not part of the app.
"""
import functools
import html
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

SECURE_PORT = 5443

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Krishak Sathi</title>
<style>
 body{{font-family:system-ui,-apple-system,"Noto Sans Devanagari",sans-serif;background:#F4F7F2;color:#17251C;margin:0;padding:24px;line-height:1.5}}
 .card{{max-width:520px;margin:0 auto;background:#fff;border-radius:18px;padding:22px;box-shadow:0 2px 10px #0001}}
 h1{{font-size:22px;color:#216B45;margin:0 0 10px}} p{{margin:8px 0}} .ne{{color:#555}}
 a.btn{{display:block;text-align:center;background:#216B45;color:#fff;text-decoration:none;font-weight:700;
       padding:14px;border-radius:12px;margin:16px 0 6px;font-size:18px}}
 small{{color:#66756B}}
</style></head>
<body><div class="card">
<h1>Opening the secure link&hellip;</h1>
<p>"My location" works only on the secure link. The first time, the phone says the connection is
<b>not private</b>: this is a test link on the project computer, so that is expected.</p>
<p><b>Android (Chrome):</b> tap <b>Advanced</b>, then <b>Proceed</b>.<br>
<b>iPhone (Safari):</b> tap <b>Show Details</b>, then <b>visit this website</b>.<br>
Then allow location when the app asks.</p>
<p class="ne">"मेरो स्थान" सुरक्षित लिंकमा मात्र चल्छ। पहिलो पटक फोनले <b>not private</b> भन्छ; यो परीक्षणको लिंक भएकाले
यस्तो देखिन्छ। Android: <b>Advanced</b> अनि <b>Proceed</b> थिच्नुहोस्। iPhone: <b>Show Details</b> अनि
<b>visit this website</b> थिच्नुहोस्। एपले सोधेपछि लोकेसन दिनुहोस्।</p>
<a class="btn" href="{link}">Open the secure link / सुरक्षित लिंक खोल्नुहोस्</a>
<small>{link}</small>
</div>
<script>setTimeout(function(){{location.href={link_js};}}, 6000);</script>
</body></html>
"""


class Handler(SimpleHTTPRequestHandler):
    secure_link = ""

    def _on_this_mac(self) -> bool:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in ("localhost", "127.0.0.1", "::1") and self.client_address[0] in ("127.0.0.1", "::1")

    def do_GET(self):
        if self._on_this_mac():
            return super().do_GET()
        if self.path in ("/", "/index.html") or self.path.startswith(("/?", "/#")):
            body = PAGE.format(link=html.escape(self.secure_link), link_js=repr(self.secure_link)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        # Any other file the old page asks for: go to the same file on the secure link.
        self.send_response(302)
        self.send_header("Location", self.secure_link + self.path.lstrip("/"))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    do_HEAD = do_GET

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")  # the Mac's own browser should not keep an old app either
        super().end_headers()


def main() -> int:
    if len(sys.argv) != 4:
        print("Use: python -m app.scripts.phone_link PORT WEB_FOLDER WIFI_ADDRESS")
        return 1
    port, web, ip = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    Handler.secure_link = f"https://{ip}:{SECURE_PORT}/"
    server = ThreadingHTTPServer(("0.0.0.0", port), functools.partial(Handler, directory=web))
    print(f"Plain link on port {port}: phones go to {Handler.secure_link}; this Mac (localhost) gets the app.", flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
