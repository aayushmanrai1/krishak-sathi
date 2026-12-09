"""Road distance and driving time from OSRM (OpenStreetMap routing). Standard library only, apart from reading settings.

STATUS: PROPOSED (OSRM is in the approved tech list). By default this uses the free public demo server
(https://router.project-osrm.org), which is meant for light use only: for real use run your own OSRM
server and set OSRM_URL in 1_backend_server/.env (or in the terminal). If OSRM cannot be reached, `road_route`
returns None and callers show the straight-line distance instead. Nothing here ever raises.
"""
import json
import os
import ssl
import urllib.request
from dataclasses import dataclass
from functools import lru_cache

from app.config import get_settings

DEFAULT_URL = "https://router.project-osrm.org"


@lru_cache
def _tls_context() -> ssl.SSLContext:
    """Certificate checking stays ON. Python from python.org on a Mac ships without trusted certificates
    (urllib then fails with CERTIFICATE_VERIFY_FAILED), so use the certifi bundle when it is installed."""
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


@dataclass(frozen=True)
class RouteInfo:
    distance_km: float
    duration_min: int


def osrm_base_url() -> str:
    """OSRM_URL from the terminal first, then from 1_backend_server/.env, else the public demo server."""
    return (os.environ.get("OSRM_URL") or get_settings().osrm_url or DEFAULT_URL).rstrip("/")


def route_url(origin: tuple[float, float], dest: tuple[float, float], base: str | None = None) -> str:
    """OSRM wants longitude,latitude order."""
    (lat1, lng1), (lat2, lng2) = origin, dest
    return f"{(base or osrm_base_url())}/route/v1/driving/{lng1:.6f},{lat1:.6f};{lng2:.6f},{lat2:.6f}?overview=false"


def parse_osrm(body) -> RouteInfo | None:
    """Pull distance (metres) and duration (seconds) out of an OSRM answer; None if it is not a good route."""
    try:
        if body["code"] != "Ok":
            return None
        route = body["routes"][0]
        metres, seconds = float(route["distance"]), float(route["duration"])
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if metres < 0 or seconds < 0:
        return None
    return RouteInfo(distance_km=round(metres / 1000, 1), duration_min=max(1, round(seconds / 60)))


def road_route(origin: tuple[float, float], dest: tuple[float, float], timeout: float = 4.0) -> RouteInfo | None:
    try:
        request = urllib.request.Request(route_url(origin, dest), headers={"User-Agent": "KrishakSathi/0.1 (student project)"})
        with urllib.request.urlopen(request, timeout=timeout, context=_tls_context()) as response:  # noqa: S310 (fixed https URL)
            return parse_osrm(json.loads(response.read().decode("utf-8")))
    except Exception:  # network down, timeout, bad JSON ... never break the page
        return None
