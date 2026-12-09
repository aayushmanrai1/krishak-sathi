"""Height above sea level for a farm location, from the free Open-Meteo elevation service (Copernicus 90 m data).

Status: PROPOSED (added 25 Nov 2026). Privacy: the location is rounded to 2 decimals (about 1 km) before it is sent,
like the ~1 km rounding the app uses when showing listing locations. Any failure returns None, and the app then
uses the district or the farmer's own choice. Certificate checking stays on (certifi).
"""
import json
import logging
import ssl
import urllib.parse
import urllib.request

import certifi

log = logging.getLogger("elevation")


def lookup_elevation(latitude: float, longitude: float, url: str) -> float | None:
    query = urllib.parse.urlencode({"latitude": round(latitude, 2), "longitude": round(longitude, 2)})
    try:
        context = ssl.create_default_context(cafile=certifi.where())
        request = urllib.request.Request(f"{url}?{query}", headers={"User-Agent": "KrishakSathi-academic-project/0.1"})
        with urllib.request.urlopen(request, timeout=8, context=context) as response:
            data = json.loads(response.read().decode("utf-8"))
        value = data.get("elevation", [None])[0]
        return float(value) if value is not None else None
    except Exception as error:  # network, bad answer: the zone falls back to the district / farmer's choice
        log.warning("Elevation lookup failed: %s: %s", type(error).__name__, error)
        return None
