"""One map for each role, and a place search for the map pickers.

STATUS: PROPOSED (added 25 Nov 2026, on the student's request "show shops on a map for buyers and farmers").
  GET /api/map?latitude=&longitude=&radius_km=    what is near me, by role:
      farmer: my farm, my own listings (exact), registered buyer shops nearby (about 1 km, no phone numbers),
              input shops (agrovets) with their phone
      buyer:  my main shop, my other shops (my_shops, 4 Dec 2026), active listings nearby (location rounded unless the
              farmer shared it exactly)
      admin:  listings, buyer shops and input shops near the given point
  GET /api/places/search?q=Suryodaya               place names in Ilam and Jhapa only (OpenStreetMap Nominatim, cached)
Only the pilot area, Ilam and Jhapa (student's decision, 25 Nov 2026): a point outside it is refused.
Privacy rules are the same as elsewhere: listing positions come from listing_rules.to_out (rounded for others), buyer
shop positions are rounded and never show phone numbers.
"""
import json
import ssl
import threading
import time
import urllib.parse
import urllib.request

import certifi
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.database import get_db
from app.deps import get_current_user
from app.geo import bounding_box, haversine_km
from app.listing_rules import PILOT_BOX, PILOT_DISTRICTS, approximate, in_pilot_area, validate_coordinates
from app.shop_rules import in_order, shops_of

router = APIRouter(prefix="/api", tags=["map"])

ILAM = (26.91, 87.93)


def _listing_out(doc: dict, user: dict):
    from app.routers.listings import to_out  # same privacy rounding as the listing pages

    return to_out(doc, user)


@router.get("/map")
def my_map(
    latitude: float | None = None,
    longitude: float | None = None,
    radius_km: float = Query(default=30, gt=0, le=150),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    role = user["role"]
    me = None
    if role == "farmer":
        farm = user.get("farm") or {}
        if farm.get("latitude") is not None:
            me = {"kind": "farm", "latitude": farm["latitude"], "longitude": farm["longitude"],
                  "label": farm.get("name") or farm.get("municipality") or farm.get("district"), "zone": farm.get("zone"),
                  "altitude_m": farm.get("altitude_m")}
    elif role == "buyer":
        shops = in_order(shops_of(db, user["_id"]))  # several shops per buyer since 4 Dec 2026: the main one first
        shop = shops[0] if shops else {}
        if shop.get("latitude") is not None:
            me = {"kind": "shop", "latitude": shop["latitude"], "longitude": shop["longitude"],
                  "label": shop.get("shop_name"), "district": shop.get("district")}
    if latitude is None or longitude is None:
        latitude, longitude = (me["latitude"], me["longitude"]) if me else ILAM
    try:
        validate_coordinates(latitude, longitude)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    min_lat, max_lat, min_lng, max_lng = bounding_box(latitude, longitude, radius_km)
    box = {"latitude": {"$gte": min_lat, "$lte": max_lat}, "longitude": {"$gte": min_lng, "$lte": max_lng}}

    def dist(lat, lng):
        return round(haversine_km(latitude, longitude, lat, lng), 1)

    listings, buyer_shops, input_shops, my_farms, my_shops = [], [], [], [], []
    if role == "farmer":  # the farmer's other farms (26 Nov 2026); the main one is "me"
        from app.farm_rules import farms_of, main_id

        farms = farms_of(user)
        main = main_id(user, farms)
        for f in farms:
            if f["id"] != main and f.get("latitude") is not None:
                my_farms.append({"id": f["id"], "name": f.get("name"), "district": f.get("district"), "zone": f.get("zone"),
                                 "altitude_m": f.get("altitude_m"), "latitude": f["latitude"], "longitude": f["longitude"],
                                 "distance_km": dist(f["latitude"], f["longitude"])})
    if role == "buyer":  # the buyer's other shops (4 Dec 2026); the main one is "me"
        for d in shops[1:]:
            if d.get("latitude") is not None:
                my_shops.append({"id": str(d["_id"]), "shop_name": d["shop_name"], "district": d["district"],
                                 "municipality": d.get("municipality"), "latitude": d["latitude"],
                                 "longitude": d["longitude"], "distance_km": dist(d["latitude"], d["longitude"])})
    if role in ("buyer", "admin"):
        for doc in db.listings.find({"status": "active", "remaining_c": {"$gt": 0}, **box}).limit(300):
            out = _listing_out(doc, user)
            if out.latitude is None:
                continue
            listings.append({**out.model_dump(mode="json"), "distance_km": dist(out.latitude, out.longitude), "mine": False})
    if role == "farmer":
        for doc in db.listings.find({"farmer_id": user["_id"], "status": {"$in": ["active", "paused"]}, "latitude": {"$ne": None}}):
            out = _listing_out(doc, user)
            listings.append({**out.model_dump(mode="json"), "distance_km": dist(out.latitude, out.longitude), "mine": True})
    if role in ("farmer", "admin"):
        for d in db.shops.find(box).limit(300):
            if d.get("latitude") is None:
                continue
            lat, lng = approximate(d["latitude"], d["longitude"])
            buyer_shops.append({"shop_name": d["shop_name"], "district": d["district"], "municipality": d.get("municipality"),
                                "latitude": lat, "longitude": lng, "distance_km": dist(lat, lng)})
        for d in db.input_shops.find({"active": True, **box}).limit(300):
            input_shops.append({"id": str(d["_id"]), "name": d["name"], "district": d["district"], "municipality": d.get("municipality"),
                                "products": d["products"], "phone": d.get("phone"), "latitude": d["latitude"],
                                "longitude": d["longitude"], "distance_km": dist(d["latitude"], d["longitude"])})
    for group in (listings, buyer_shops, input_shops):
        group.sort(key=lambda x: x["distance_km"])
    return {
        "role": role, "center": {"latitude": latitude, "longitude": longitude}, "radius_km": radius_km, "me": me,
        "area": {"districts": list(PILOT_DISTRICTS), "south": PILOT_BOX[0], "west": PILOT_BOX[1], "north": PILOT_BOX[2], "east": PILOT_BOX[3]},
        "listings": listings, "buyer_shops": buyer_shops, "input_shops": input_shops, "my_farms": my_farms, "my_shops": my_shops,
        "note": "Distances are straight-line. Other people's farms and shops are shown about 1 km from their real place.",
    }


# ---------------- place search (for the map pickers) ----------------


def pilot_places(items: list[dict]) -> list[dict]:
    """Keep places inside the Ilam-Jhapa box whose address names Ilam or Jhapa (drops the edges of nearby districts)."""
    keep, seen = [], set()
    for x in items:
        if x["name"] in seen or not in_pilot_area(x["latitude"], x["longitude"]):
            continue
        if any(d.lower() in x["name"].lower() for d in PILOT_DISTRICTS):
            seen.add(x["name"])  # the same name twice (a town and its bus park, say) is shown once
            keep.append(x)
    return keep[:6]
_cache: dict[str, list] = {}
_lock = threading.Lock()
_last_call = [0.0]
NOMINATIM = "https://nominatim.openstreetmap.org/search"


@router.get("/places/search")
def search_places(q: str = Query(min_length=2, max_length=80), user: dict = Depends(get_current_user)):
    """Place names in Ilam and Jhapa only. OpenStreetMap's Nominatim allows one request per second, so answers are
    cached and calls are spaced out."""
    key = " ".join(q.lower().split())
    if key in _cache:
        return {"items": _cache[key], "source": "OpenStreetMap Nominatim"}
    with _lock:
        wait = 1.1 - (time.monotonic() - _last_call[0])
        if wait > 0:
            time.sleep(wait)
        south, west, north, east = PILOT_BOX
        query = urllib.parse.urlencode({"q": q, "format": "jsonv2", "countrycodes": "np", "limit": 10, "bounded": 1,
                                        "viewbox": f"{west},{north},{east},{south}", "accept-language": "en"})
        request = urllib.request.Request(f"{NOMINATIM}?{query}", headers={"User-Agent": "KrishakSathi-academic-project/0.1"})
        try:
            with urllib.request.urlopen(request, timeout=10, context=ssl.create_default_context(cafile=certifi.where())) as r:
                raw = json.loads(r.read().decode("utf-8"))
        except Exception:
            raise HTTPException(status_code=503, detail="Place search is not available right now. Move the map by hand instead.")
        finally:
            _last_call[0] = time.monotonic()
    items = [{"name": x.get("display_name", "")[:160], "latitude": float(x["lat"]), "longitude": float(x["lon"])} for x in raw]
    items = pilot_places(items)
    if len(_cache) > 500:
        _cache.clear()
    _cache[key] = items
    return {"items": items, "source": "OpenStreetMap Nominatim"}


# ---------------- problems the app reports (for finding the cause on a phone) ----------------
class ClientLogIn(BaseModel):
    event: str = Field(max_length=40)
    detail: str | None = Field(default=None, max_length=200)


@router.post("/client-log")
def client_log(payload: ClientLogIn, request: Request, user: dict = Depends(get_current_user)):
    """The app notes why "My location" failed (the phone's own words). Only written to the server log, never stored;
    no location is sent. Added 26 Nov 2026 to find why location fails on a phone."""
    agent = (request.headers.get("user-agent") or "")[:160]
    print(f"CLIENT {payload.event}: {payload.detail or '-'} | role={user['role']} | {agent}", flush=True)
    return {"ok": True}
