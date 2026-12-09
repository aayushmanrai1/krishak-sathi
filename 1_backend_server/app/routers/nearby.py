"""Find active listings near a point (a buyer's shop, or any map position).

GET /api/nearby/listings?latitude=&longitude=&radius_km=&crop=&limit=

If latitude/longitude are left out, a buyer's saved shop location is used.
Privacy: distances use the listing's APPROXIMATE location (about 1 km) unless the farmer chose to share the exact one,
so buyers cannot work out a farm's exact position from repeated searches.
Status: PROPOSED. Straight-line search is tested. Road distance (OSRM, /route) is written and unit-tested with mocked answers;
the live OSRM call has not been tested yet.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.database import get_db
from app.deps import get_current_user
from app.geo import bounding_box, haversine_km
from app.listing_rules import validate_coordinates
from app.listing_schemas import Crop
from app.routers.listings import to_out, with_farmer_ratings
from app.orders_core import oid
from app.routing import road_route
from app.shop_rules import main_shop
from app.shop_schemas import NearbyItem, NearbyPage, RouteOut

router = APIRouter(prefix="/api/nearby", tags=["nearby"])

CANDIDATE_LIMIT = 500


@router.get("/listings", response_model=NearbyPage)
def nearby_listings(
    latitude: float | None = None,
    longitude: float | None = None,
    radius_km: float = Query(default=25, gt=0, le=200),
    crop: Crop | None = None,
    limit: int = Query(default=20, ge=1, le=50),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    if latitude is None and longitude is None and user["role"] == "buyer":
        shop = main_shop(db, user["_id"]) or {}  # the main shop (several shops per buyer since 4 Dec 2026)
        latitude, longitude = shop.get("latitude"), shop.get("longitude")
    if latitude is None or longitude is None:
        raise HTTPException(status_code=422, detail="Give latitude and longitude, or save your shop location first.")
    try:
        validate_coordinates(latitude, longitude)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    min_lat, max_lat, min_lng, max_lng = bounding_box(latitude, longitude, radius_km)
    query: dict = {
        "status": "active",
        "remaining_c": {"$gt": 0},
        "latitude": {"$gte": min_lat, "$lte": max_lat},
        "longitude": {"$gte": min_lng, "$lte": max_lng},
    }
    if crop:
        query["crop"] = crop

    items = []
    docs = list(db.listings.find(query).limit(CANDIDATE_LIMIT))
    outs = with_farmer_ratings(db, docs, [to_out(doc, user) for doc in docs])  # privacy rounding for this viewer
    for out in outs:
        distance = haversine_km(latitude, longitude, out.latitude, out.longitude)
        if distance <= radius_km:
            items.append(NearbyItem(distance_km=round(distance, 1), listing=out))
    items.sort(key=lambda i: i.distance_km)
    return NearbyPage(
        origin_latitude=latitude, origin_longitude=longitude, radius_km=radius_km,
        total=len(items), items=items[:limit],
    )


@router.get("/route", response_model=RouteOut)
def route_to_listing(
    listing_id: str,
    latitude: float | None = None,
    longitude: float | None = None,
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Road distance and driving time from a point (or the buyer's saved shop) to one active listing.

    Uses the same privacy-rounded listing location as the search. If routing is unavailable, only the
    straight-line distance is returned (source = 'straight_line')."""
    if latitude is None and longitude is None and user["role"] == "buyer":
        shop = main_shop(db, user["_id"]) or {}  # the main shop (several shops per buyer since 4 Dec 2026)
        latitude, longitude = shop.get("latitude"), shop.get("longitude")
    if latitude is None or longitude is None:
        raise HTTPException(status_code=422, detail="Give latitude and longitude, or save your shop location first.")
    try:
        validate_coordinates(latitude, longitude)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    doc = db.listings.find_one({"_id": oid(listing_id, "Listing"), "status": "active"})
    if doc is None:
        raise HTTPException(status_code=404, detail="Listing not found.")
    out = to_out(doc, user)
    if out.latitude is None or out.longitude is None:
        raise HTTPException(status_code=422, detail="This listing has no location.")
    straight = round(haversine_km(latitude, longitude, out.latitude, out.longitude), 1)
    info = road_route((latitude, longitude), (out.latitude, out.longitude))
    if info is None:
        return RouteOut(straight_km=straight, source="straight_line")
    return RouteOut(straight_km=straight, road_km=info.distance_km, drive_minutes=info.duration_min, source="osrm")
