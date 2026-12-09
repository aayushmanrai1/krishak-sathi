"""Find farm-input shops (agrovets, seed and fertilizer shops) in Ilam and Jhapa on OpenStreetMap and save them as a
CSV for the admin to review and import (Admin > More > Input shop directory > Import shops from a CSV).

  .venv/bin/python -m app.scripts.osm_input_shops

Writes 5_data_and_sources/input_shops/osm_candidates.csv (name, district, municipality, products, phone, latitude, longitude, osm_id).
Data © OpenStreetMap contributors (ODbL). It is a starting list: OpenStreetMap is incomplete in rural Nepal, and the
admin should confirm each shop (by phone) before importing. Nothing is added to the app by this script.
The public Overpass service is shared, so the script asks once and, when busy, waits longer each time (30 s, 60 s, ...).
Status: PROPOSED (25 Nov 2026).
"""
import csv
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import certifi

OUT = Path(__file__).resolve().parents[3] / "5_data_and_sources" / "input_shops" / "osm_candidates.csv"
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
BBOX = "26.30,87.55,27.25,88.25"  # Ilam and Jhapa (south, west, north, east)
QUERY = f"""[out:json][timeout:60];
(
  nwr["shop"~"^(agrarian|farm|garden_centre|seeds|fertilizer)$"]({BBOX});
  nwr["shop"]["name"~"agro|krishi|agrovet|kisan|seed|fertili|कृषि|एग्रो|बीउ",i]({BBOX});
  nwr["name"~"agrovet|agro vet|krishi sewa|krishi kendra",i]({BBOX});
);
out center tags;"""


NOT_INPUTS = re.compile(r"meat|butcher|chicken|mutton|fish|dairy|momo|hotel|restaurant", re.I)


def district_for(lat: float, lon: float, tags: dict) -> str:
    text = " ".join(str(tags.get(k, "")) for k in ("addr:district", "addr:city", "is_in", "addr:full")).lower()
    if "jhapa" in text or "झापा" in text:
        return "Jhapa"
    if "ilam" in text or "इलाम" in text:
        return "Ilam"
    return "Jhapa" if lat < 26.75 else "Ilam"  # Jhapa is the plain in the south; a rough split, check by hand


def fetch() -> dict:
    context = ssl.create_default_context(cafile=certifi.where())
    data = urllib.parse.urlencode({"data": QUERY}).encode()
    wait = 30
    for attempt in range(6):
        for url in ENDPOINTS:
            request = urllib.request.Request(url, data=data, headers={"User-Agent": "KrishakSathi-academic-project/0.1"})
            try:
                with urllib.request.urlopen(request, timeout=90, context=context) as response:
                    return json.loads(response.read().decode("utf-8"))
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
                print(f"{url}: busy or failed ({error}); ", end="", flush=True)
        print(f"waiting {wait} s")
        time.sleep(wait)
        wait *= 2
    raise SystemExit("OpenStreetMap search is busy. Nothing was written; try again later.")


def main() -> int:
    elements = fetch().get("elements", [])
    rows, seen = [], set()
    for e in elements:
        tags = e.get("tags", {})
        name = (tags.get("name:en") or tags.get("name") or "").strip()
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        if not name or lat is None or (name.lower(), round(lat, 3)) in seen:
            continue
        if NOT_INPUTS.search(name):  # shop=farm also matches meat and dairy shops (found 25 Nov 2026)
            continue
        seen.add((name.lower(), round(lat, 3)))
        products = tags.get("description") or {"agrarian": "seeds, fertilizer, farm inputs", "seeds": "seeds",
                                               "fertilizer": "fertilizer", "garden_centre": "seeds, plants",
                                               "farm": "farm products"}.get(tags.get("shop", ""), "farm inputs")
        rows.append({
            "name": name[:80], "district": district_for(lat, lon, tags),
            "municipality": (tags.get("addr:city") or tags.get("addr:place") or "")[:80],
            "products": products[:200], "phone": tags.get("phone") or tags.get("contact:phone") or "",
            "latitude": round(lat, 6), "longitude": round(lon, 6), "osm_id": f"{e['type']}/{e['id']}",
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "district", "municipality", "products", "phone", "latitude", "longitude", "osm_id"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} shops found; written to {OUT}. Data © OpenStreetMap contributors (ODbL). Review before importing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
