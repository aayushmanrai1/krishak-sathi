"""The old plain phone link sends phones to the secure link; this Mac (localhost) still gets the app (26 Nov 2026)."""
import functools
import http.client
import threading
from http.server import ThreadingHTTPServer

from app.scripts.phone_link import Handler


def _serve(tmp_path):
    (tmp_path / "index.html").write_text("<html>WEB-APP-FILE</html>", encoding="utf-8")
    Handler.secure_link = "https://192.168.18.80:5443/"
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _get(server, path, host):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
    conn.request("GET", path, headers={"Host": host})
    r = conn.getresponse()
    return r.status, r.getheader("Location"), r.read().decode("utf-8")


def test_phone_gets_the_explanation_and_the_secure_link(tmp_path):
    server = _serve(tmp_path)
    try:
        status, _, body = _get(server, "/", "192.168.18.80:5050")
        assert status == 200 and "https://192.168.18.80:5443/" in body and "Proceed" in body and "WEB-APP-FILE" not in body
        status, location, _ = _get(server, "/main.dart.js", "192.168.18.80:5050")
        assert status == 302 and location == "https://192.168.18.80:5443/main.dart.js"
    finally:
        server.shutdown()


def test_this_mac_still_gets_the_app(tmp_path):
    server = _serve(tmp_path)
    try:
        status, _, body = _get(server, "/", "localhost:5050")
        assert status == 200 and "WEB-APP-FILE" in body
    finally:
        server.shutdown()
