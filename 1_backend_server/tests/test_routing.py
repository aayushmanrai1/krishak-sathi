from app import routing
from app.routing import RouteInfo, parse_osrm, road_route, route_url


def test_url_uses_longitude_first():
    url = route_url((26.91, 87.93), (26.64, 87.99), base="http://x")
    assert url == "http://x/route/v1/driving/87.930000,26.910000;87.990000,26.640000?overview=false"


def test_parse_good_answer():
    body = {"code": "Ok", "routes": [{"distance": 40250.4, "duration": 3690}]}
    assert parse_osrm(body) == RouteInfo(distance_km=40.3, duration_min=62)


def test_parse_minimum_one_minute():
    assert parse_osrm({"code": "Ok", "routes": [{"distance": 10, "duration": 3}]}).duration_min == 1


def test_parse_bad_answers_give_none():
    for body in (None, {}, {"code": "NoRoute"}, {"code": "Ok", "routes": []}, {"code": "Ok", "routes": [{"distance": "x", "duration": 1}]},
                 {"code": "Ok", "routes": [{"distance": -1, "duration": 1}]}, "text"):
        assert parse_osrm(body) is None


def test_network_failure_gives_none(monkeypatch):
    def boom(*a, **k):
        raise OSError("offline")
    monkeypatch.setattr(routing.urllib.request, "urlopen", boom)
    assert road_route((26.9, 87.9), (26.6, 87.9)) is None


def test_env_override(monkeypatch):
    monkeypatch.setenv("OSRM_URL", "http://my-osrm:5000/")
    assert routing.osrm_base_url() == "http://my-osrm:5000"


def test_osrm_url_from_settings(monkeypatch):
    """OSRM_URL in 1_backend_server/.env is used when it is not set in the terminal."""
    from types import SimpleNamespace

    monkeypatch.delenv("OSRM_URL", raising=False)
    monkeypatch.setattr(routing, "get_settings", lambda: SimpleNamespace(osrm_url="http://from-env-file:5000/"))
    assert routing.osrm_base_url() == "http://from-env-file:5000"


def test_osrm_default_when_nothing_set(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.delenv("OSRM_URL", raising=False)
    monkeypatch.setattr(routing, "get_settings", lambda: SimpleNamespace(osrm_url=""))
    assert routing.osrm_base_url() == routing.DEFAULT_URL


def test_certificate_checking_stays_on():
    """The OSRM call uses a trusted-certificate bundle (certifi) but never turns checking off."""
    import ssl

    ctx = routing._tls_context()
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.check_hostname is True


def test_road_route_passes_the_tls_context(monkeypatch):
    seen = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"code": "Ok", "routes": [{"distance": 8300, "duration": 600}]}'

    def fake_urlopen(request, timeout, context):
        seen["context"] = context
        return FakeResponse()

    monkeypatch.setattr(routing.urllib.request, "urlopen", fake_urlopen)
    assert road_route((26.88, 87.92), (26.91, 87.93)) == RouteInfo(distance_km=8.3, duration_min=10)
    assert seen["context"] is routing._tls_context()
