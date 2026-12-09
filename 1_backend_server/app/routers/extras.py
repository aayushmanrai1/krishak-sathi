"""Crop reports, crop guidance, input-shop directory, nearby shops, admin price entry.

STATUS: PROPOSED (from the UI design; needs supervisor approval). No AI, no photo upload, no payments.
  POST /api/crop-reports                      farmer sends a crop problem (text only) to the admin / agriculture officer
  GET  /api/crop-reports                      farmer: own reports; admin: all (filter by status)
  POST /api/admin/crop-reports/{id}/status    admin marks reviewed / needs details / referred (logged)
  PUT  /api/admin/guides/{crop}               admin saves VERIFIED guidance (nothing is pre-filled by the app)
  GET  /api/guides, /api/guides/{crop}        everyone: only published guides (admin sees drafts too)
  POST/GET /api/input-shops, POST /api/admin/input-shops/{id}/active   directory of farm-input shops (admin-entered)
  GET  /api/nearby/shops                      farmers/admins: registered buyer shops nearby (approximate positions)
  POST /api/admin/market-prices               admin enters a price by hand (login-based; the older X-Admin-Key route still exists)
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.audit import log_admin_action
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.extras_schemas import (
    ActiveIn, CropReportIn, CropReportOut, CropReportPage, CropReportStatusIn, GuideIn, GuideOut,
    InputShopIn, InputShopOut, InputShopPage, NearbyShop, NearbyShopsOut, ReportStatus,
)
from app.geo import bounding_box, haversine_km
from app.listing_rules import approximate, validate_coordinates
from app.listing_schemas import Crop
from app.orders_core import oid
from app.prices_store import save_price
from app.schemas import AdminPriceIn, PriceOut

router = APIRouter(prefix="/api", tags=["extras"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------- crop reports ----------------
def _report_out(d: dict) -> CropReportOut:
    return CropReportOut(
        id=str(d["_id"]), farmer_id=str(d["farmer_id"]), farmer_name=d["farmer_name"], crop=d["crop"],
        symptoms=d["symptoms"], duration=d["duration"], district=d.get("district"), status=d["status"],
        admin_note=d.get("admin_note"), zone=d.get("zone"), altitude_m=d.get("altitude_m"), photo_id=d.get("photo_id"),
        created_at=d["created_at"], updated_at=d["updated_at"],
    )


@router.post("/crop-reports", response_model=CropReportOut, status_code=201)
def create_report(payload: CropReportIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    if db.crop_reports.count_documents({"farmer_id": user["_id"], "created_at": {"$gt": _now().replace(hour=0, minute=0, second=0, microsecond=0)}}) >= 10:
        raise HTTPException(status_code=429, detail="You have sent many reports today. Please wait until tomorrow.")
    stamp = _now()
    doc = {
        "farmer_id": user["_id"], "farmer_name": user["full_name"], "crop": payload.crop,
        "symptoms": payload.symptoms, "duration": payload.duration,
        "district": payload.district or (user.get("farm") or {}).get("district"),
        # The farm's zone and height help the person who answers (25 Nov 2026).
        "zone": (user.get("farm") or {}).get("zone"), "altitude_m": (user.get("farm") or {}).get("altitude_m"),
        "status": "new", "admin_note": None, "created_at": stamp, "updated_at": stamp,
    }
    doc["_id"] = db.crop_reports.insert_one(doc).inserted_id
    return _report_out(doc)


@router.get("/crop-reports", response_model=CropReportPage)
def list_reports(
    status: ReportStatus | None = None,
    limit: int = Query(default=30, ge=1, le=100),
    user: dict = Depends(require_roles("farmer", "admin")),
    db: Database = Depends(get_db),
):
    query: dict = {} if user["role"] == "admin" else {"farmer_id": user["_id"]}
    if status:
        query["status"] = status
    docs = db.crop_reports.find(query).sort("created_at", -1).limit(limit)
    return CropReportPage(total=db.crop_reports.count_documents(query), items=[_report_out(d) for d in docs])


@router.post("/admin/crop-reports/{report_id}/status", response_model=CropReportOut)
def set_report_status(report_id: str, payload: CropReportStatusIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    doc = db.crop_reports.find_one_and_update(
        {"_id": oid(report_id, "Report")},
        {"$set": {"status": payload.status, "admin_note": payload.note, "updated_at": _now()}},
        return_document=True,
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    log_admin_action(db, admin, f"crop_report_{payload.status}", "crop_report", doc["_id"], payload.note)
    return _report_out(doc)


# ---------------- crop guidance ----------------
def _guide_out(d: dict) -> GuideOut:
    return GuideOut(
        crop=d["crop"], seed_rate=d.get("seed_rate"), compost=d.get("compost"), fertilizer=d.get("fertilizer"),
        timing=d.get("timing"), source=d["source"], seed_per_ropani=d.get("seed_per_ropani"),
        seed_unit=d.get("seed_unit"), compost_kg_per_ropani=d.get("compost_kg_per_ropani"),
        published=d["published"], updated_at=d["updated_at"],
    )


@router.put("/admin/guides/{crop}", response_model=GuideOut)
def save_guide(crop: Crop, payload: GuideIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    doc = {**payload.model_dump(), "crop": crop, "updated_at": _now(), "updated_by": admin["_id"]}
    db.guides.update_one({"crop": crop}, {"$set": doc}, upsert=True)
    log_admin_action(db, admin, "guide_saved", "guide", crop, f"published={payload.published}; source={payload.source}")
    return _guide_out(doc)


@router.get("/guides", response_model=list[GuideOut])
def list_guides(user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    query = {} if user["role"] == "admin" else {"published": True}
    return [_guide_out(d) for d in db.guides.find(query).sort("crop", 1)]


@router.get("/guides/{crop}", response_model=GuideOut)
def get_guide(crop: Crop, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    query: dict = {"crop": crop}
    if user["role"] != "admin":
        query["published"] = True
    doc = db.guides.find_one(query)
    if doc is None:
        raise HTTPException(status_code=404, detail="No verified guidance has been published for this crop yet.")
    return _guide_out(doc)


# ---------------- input-shop directory ----------------
def _shop_out(d: dict) -> InputShopOut:
    return InputShopOut(
        id=str(d["_id"]), name=d["name"], district=d["district"], municipality=d.get("municipality"),
        products=d["products"], phone=d.get("phone"), latitude=d.get("latitude"), longitude=d.get("longitude"),
        active=d["active"],
    )


@router.post("/input-shops", response_model=InputShopOut, status_code=201)
def add_input_shop(payload: InputShopIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    doc = {**payload.model_dump(), "active": True, "created_at": _now()}
    doc["_id"] = db.input_shops.insert_one(doc).inserted_id
    log_admin_action(db, admin, "input_shop_added", "input_shop", doc["_id"], payload.name)
    return _shop_out(doc)


@router.get("/input-shops", response_model=InputShopPage)
def list_input_shops(
    q: str | None = Query(default=None, max_length=60),
    district: str | None = Query(default=None, max_length=60),
    limit: int = Query(default=30, ge=1, le=100),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    import re

    query: dict = {} if user["role"] == "admin" else {"active": True}
    if q:
        pattern = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"name": pattern}, {"products": pattern}]
    if district:
        query["district"] = {"$regex": f"^{re.escape(district.strip())}$", "$options": "i"}
    docs = db.input_shops.find(query).sort("name", 1).limit(limit)
    return InputShopPage(total=db.input_shops.count_documents(query), items=[_shop_out(d) for d in docs])


@router.post("/admin/input-shops/{shop_id}/active", response_model=InputShopOut)
def set_input_shop_active(shop_id: str, payload: ActiveIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    doc = db.input_shops.find_one_and_update({"_id": oid(shop_id, "Shop")}, {"$set": {"active": payload.active}}, return_document=True)
    if doc is None:
        raise HTTPException(status_code=404, detail="Shop not found.")
    log_admin_action(db, admin, "input_shop_active" if payload.active else "input_shop_hidden", "input_shop", doc["_id"], doc["name"])
    return _shop_out(doc)


# ---------------- nearby buyer shops (for farmers) ----------------
@router.get("/nearby/shops", response_model=NearbyShopsOut)
def nearby_shops(
    latitude: float,
    longitude: float,
    radius_km: float = Query(default=25, gt=0, le=200),
    limit: int = Query(default=20, ge=1, le=50),
    user: dict = Depends(require_roles("farmer", "admin")),
    db: Database = Depends(get_db),
):
    """Registered buyer shops near a point. Shop positions are rounded (~1 km) and phone numbers are never shown."""
    try:
        validate_coordinates(latitude, longitude)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    min_lat, max_lat, min_lng, max_lng = bounding_box(latitude, longitude, radius_km)
    query = {"latitude": {"$gte": min_lat, "$lte": max_lat}, "longitude": {"$gte": min_lng, "$lte": max_lng}}
    items = []
    for d in db.shops.find(query).limit(500):
        if d.get("latitude") is None or d.get("longitude") is None:
            continue
        lat, lng = approximate(d["latitude"], d["longitude"])
        km = haversine_km(latitude, longitude, lat, lng)
        if km <= radius_km:
            items.append(NearbyShop(shop_name=d["shop_name"], district=d["district"], municipality=d.get("municipality"),
                                    latitude=lat, longitude=lng, distance_km=round(km, 1)))
    items.sort(key=lambda s: s.distance_km)
    return NearbyShopsOut(origin_latitude=latitude, origin_longitude=longitude, radius_km=radius_km, items=items[:limit])


# ---------------- admin enters a price by hand ----------------
@router.post("/admin/market-prices", response_model=PriceOut)
def admin_add_price(payload: AdminPriceIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    """Fallback when the Kalimati reader cannot get a price. Replaces the same item on the same day. Logged."""
    doc = save_price(
        db, name_ne=payload.item_name_ne, name_en=payload.item_name_en, unit=payload.unit,
        price_min=payload.price_min, price_max=payload.price_max, price_avg=payload.price_avg,
        price_date_bs=payload.price_date_bs, source="admin_manual", source_url=payload.source_note,
    )
    log_admin_action(db, admin, "price_entered", "market_price", doc["item_key"], f"{payload.price_date_bs} {payload.item_name_ne}")
    return doc
