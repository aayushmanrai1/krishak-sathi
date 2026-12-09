"""Zone-based Guide: my farm and its zone, crop practices from a verified book, CSV imports, photo on a crop report.

STATUS: PROPOSED (added 25 Nov 2026). Rules: app/zone_rules.py, app/practice_rules.py. No AI and no invented numbers:
practices come only from an admin-imported CSV made from a government book (source + page on every row), and a
farmer sees a practice only after the admin has published it.
  GET  /api/zones                              the zone height limits in use
  GET  /api/me/farm, PUT /api/me/farm          farmer: the main farm (district, location, height -> zone or own choice)
  GET/POST /api/me/farms, PUT/DELETE /api/me/farms/{id}, POST /api/me/farms/{id}/main
                                               farmer: several farms; the main one gives the Guide's zone (26 Nov 2026)
  GET  /api/practices?crop=&zone=              practices for a crop and zone (farmers: published only)
  POST /api/practices/{id}/amounts             fertilizer and seed for an area (ropani, aana, bigha, kattha, ...)
  POST /api/admin/practices/import             admin: upload the CSV (rows are saved as not yet checked)
  POST /api/admin/practices/{id}/publish       admin: mark checked / publish / hide (logged)
  POST /api/admin/practices/publish-all        admin: after checking the table against the book, publish every row (logged)
  DELETE /api/admin/practices/{id}             admin (logged)
  POST /api/admin/input-shops/import           admin: many input shops from a CSV (logged)
  POST /api/crop-reports/{id}/photo            farmer: one photo on their own crop report
"""
import csv
import io
from datetime import date, datetime, timedelta, timezone

from bson import Binary, ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ValidationError
from pymongo.database import Database

from app.audit import log_admin_action
from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.elevation import lookup_elevation
from app.farm_rules import MAX_FARMS, default_name, farms_of, main_id, stored
from app.extras_schemas import InputShopIn
from app.guidance_schemas import (
    AmountsIn, CsvImportIn, FarmIn, FarmList, FarmOut, ImportOut, PracticeOut, PracticePage, PublishAllIn, PublishAllOut, PublishIn,
    ReportPhotoIn, Zone, ZoneInfo,
)
from app.listing_schemas import Crop
from app.orders_core import oid
from app.photo_rules import PhotoError, decode_photo
from app.practice_rules import amounts_for_area, fits_zone, read_csv, to_ropani
from app.zone_rules import approx_bs_month, decide_zone

router = APIRouter(prefix="/api", tags=["guidance"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _limits() -> ZoneInfo:
    s = get_settings()
    return ZoneInfo(terai_max_m=s.zone_terai_max_m, mid_max_m=s.zone_mid_max_m)


@router.get("/zones", response_model=ZoneInfo)
def zones():
    return _limits()


# ---------------- my farms ----------------
def _farm_out(farm: dict | None, main: str | None = None) -> FarmOut:
    farm = farm or {}
    return FarmOut(
        id=farm.get("id"), name=farm.get("name"), is_main=bool(farm.get("id")) and farm.get("id") == main,
        district=farm.get("district"), municipality=farm.get("municipality"), latitude=farm.get("latitude"),
        longitude=farm.get("longitude"), altitude_m=farm.get("altitude_m"), altitude_source=farm.get("altitude_source"),
        zone=farm.get("zone"), zone_source=farm.get("zone_source"), limits=_limits(), saved=bool(farm),
    )


def _work_out(payload: FarmIn, keep: dict | None = None) -> dict:
    """District, place, height and zone for one farm (height looked up from the place unless the farmer typed it)."""
    s = get_settings()
    altitude, altitude_source = payload.altitude_m, "farmer" if payload.altitude_m is not None else None
    if altitude is None and payload.latitude is not None and s.elevation_lookup:
        found = lookup_elevation(payload.latitude, payload.longitude, s.elevation_url)
        if found is not None:
            altitude, altitude_source = int(round(found)), "lookup"
    zone, why = decide_zone(payload.zone, altitude, payload.district, s.zone_terai_max_m, s.zone_mid_max_m)
    return {
        **(keep or {}), "district": payload.district, "municipality": payload.municipality, "latitude": payload.latitude,
        "longitude": payload.longitude, "altitude_m": altitude, "altitude_source": altitude_source,
        "zone": zone, "zone_source": why, "updated_at": _now(),
    }


def _save(db: Database, user: dict, farms: list[dict], main: str | None) -> None:
    db.users.update_one({"_id": user["_id"]}, {"$set": stored(farms, main)})


def _list(farms: list[dict], main: str | None) -> FarmList:
    return FarmList(items=[_farm_out(f, main) for f in farms], main_id=main, max_farms=MAX_FARMS, limits=_limits())


def _find(farms: list[dict], farm_id: str) -> dict:
    for f in farms:
        if f["id"] == farm_id:
            return f
    raise HTTPException(status_code=404, detail="Farm not found.")


@router.get("/me/farm", response_model=FarmOut)
def my_farm(user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    """The main farm (the Guide's advice is for this one)."""
    farms = farms_of(user)
    main = main_id(user, farms)
    return _farm_out(next((f for f in farms if f["id"] == main), None), main)


@router.put("/me/farm", response_model=FarmOut)
def save_farm(payload: FarmIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    """Saves the main farm (makes the first farm when there is none)."""
    farms = farms_of(user)
    main = main_id(user, farms)
    if main is None:
        farm = _work_out(payload, {"id": str(ObjectId()), "name": payload.name or default_name(farms)})
        farms.append(farm)
        main = farm["id"]
    else:
        old = _find(farms, main)
        farm = _work_out(payload, {"id": old["id"], "name": payload.name or old.get("name")})
        farms = [farm if f["id"] == main else f for f in farms]
    _save(db, user, farms, main)
    return _farm_out(farm, main)


@router.get("/me/farms", response_model=FarmList)
def list_farms(user: dict = Depends(require_roles("farmer"))):
    farms = farms_of(user)
    return _list(farms, main_id(user, farms))


@router.post("/me/farms", response_model=FarmOut, status_code=201)
def add_farm(payload: FarmIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    farms = farms_of(user)
    if len(farms) >= MAX_FARMS:
        raise HTTPException(status_code=409, detail=f"You can keep at most {MAX_FARMS} farms. Delete one first.")
    farm = _work_out(payload, {"id": str(ObjectId()), "name": payload.name or default_name(farms)})
    farms.append(farm)
    main = main_id(user, farms)
    _save(db, user, farms, main)
    return _farm_out(farm, main)


@router.put("/me/farms/{farm_id}", response_model=FarmOut)
def edit_farm(farm_id: str, payload: FarmIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    """Edit one farm. Sending no latitude/longitude removes the farm's place from the map."""
    farms = farms_of(user)
    old = _find(farms, farm_id)
    farm = _work_out(payload, {"id": farm_id, "name": payload.name or old.get("name")})
    farms = [farm if f["id"] == farm_id else f for f in farms]
    main = main_id(user, farms)
    _save(db, user, farms, main)
    return _farm_out(farm, main)


@router.delete("/me/farms/{farm_id}", response_model=FarmList)
def delete_farm(farm_id: str, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    """Delete one farm. If it was the main farm, the next farm becomes the main one."""
    farms = farms_of(user)
    _find(farms, farm_id)
    farms = [f for f in farms if f["id"] != farm_id]
    main = main_id({"main_farm_id": user.get("main_farm_id")}, farms)
    _save(db, user, farms, main)
    return _list(farms, main)


@router.post("/me/farms/{farm_id}/main", response_model=FarmList)
def set_main_farm(farm_id: str, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    """Choose which farm the Guide's advice is for."""
    farms = farms_of(user)
    _find(farms, farm_id)
    _save(db, user, farms, farm_id)
    return _list(farms, farm_id)


# ---------------- crop practices ----------------
def _practice_out(d: dict) -> PracticeOut:
    return PracticeOut(
        id=str(d["_id"]), crop=d["crop"], group_ne=d.get("group_ne"), varieties=d["varieties"], timing=d["timing"],
        months=d["months"], per_ropani=d["per_ropani"], row_cm=d.get("row_cm"), plant_cm=d.get("plant_cm"), seed=d["seed"],
        days_to_harvest=d.get("days_to_harvest"), notes=d.get("notes"), source=d["source"], page=d["page"],
        check_note=d.get("check_note"), verified=d.get("verified", False), published=d.get("published", False),
    )


def current_bs_month(db: Database) -> tuple[int, bool]:
    """The Nepali month now: from the newest Kalimati list if it is recent (exact), else from the calendar (about)."""
    newest = db.market_prices.find_one({"source": {"$ne": "demo_seed"}}, {"price_date_bs": 1, "fetched_at": 1},
                                       sort=[("price_date_bs", -1)])
    if newest and newest.get("fetched_at"):
        fetched = newest["fetched_at"]
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        if _now() - fetched < timedelta(days=3):
            try:
                return int(newest["price_date_bs"].split("-")[1]), True
            except (ValueError, IndexError):
                pass
    return approx_bs_month(date.today()), False


@router.get("/practices", response_model=PracticePage)
def list_practices(
    crop: Crop | None = None,
    zone: Zone | None = None,
    show_all: bool = Query(default=False, alias="all", description="Admin: include unpublished and every zone"),
    all_zones: bool = Query(default=False, description="Published practices for every zone"),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    query: dict = {}
    if crop:
        query["crop"] = crop
    admin_all = user["role"] == "admin" and show_all
    if not admin_all:
        query["published"] = True
    if zone is None and not admin_all and not all_zones:
        zone = ((user.get("farm") or {}).get("zone")) or None
    docs = list(db.crop_practices.find(query).sort([("crop", 1), ("page", 1), ("varieties", 1)]))
    if zone and not admin_all:
        docs = [d for d in docs if fits_zone(d, zone)]
    month, exact = current_bs_month(db)
    return PracticePage(zone=zone, current_month=month, month_is_exact=exact, items=[_practice_out(d) for d in docs])


@router.post("/practices/{practice_id}/amounts")
def practice_amounts(practice_id: str, payload: AmountsIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    query: dict = {"_id": oid(practice_id, "Practice")}
    if user["role"] != "admin":
        query["published"] = True
    doc = db.crop_practices.find_one(query)
    if doc is None:
        raise HTTPException(status_code=404, detail="This guidance is not published.")
    try:
        ropani = to_ropani(payload.area, payload.unit)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {**amounts_for_area(doc, ropani), "source": doc["source"], "page": doc["page"],
            "note": "Amounts come from the book's per-ropani figures. Check with your agriculture office before use."}


@router.post("/admin/practices/import", response_model=ImportOut)
def import_practices(payload: CsvImportIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    good, errors = read_csv(payload.csv)
    if errors:  # all or nothing, so a half-imported table never reaches farmers
        return ImportOut(added=0, updated=0, errors=errors)
    added = updated = 0
    stamp = _now()
    for p in good:
        key = {"crop": p["crop"], "varieties": p["varieties"]}
        existing = db.crop_practices.find_one(key, {"_id": 1})
        db.crop_practices.update_one(
            key,
            # "Publish straight away" is only for a table the admin has already checked, so it also marks it checked.
            {"$set": {**p, "verified": payload.publish, "published": payload.publish, "updated_at": stamp, "updated_by": admin["_id"]},
             "$setOnInsert": {"created_at": stamp}},
            upsert=True,
        )
        if existing:
            updated += 1
        else:
            added += 1
    log_admin_action(db, admin, "practices_imported", "crop_practice", None,
                     f"{added} added, {updated} updated; published={payload.publish}; source={good[0]['source'] if good else ''}")
    return ImportOut(added=added, updated=updated, errors=[])


@router.post("/admin/practices/publish-all", response_model=PublishAllOut)
def publish_all_practices(payload: PublishAllIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    """One button for the admin who has gone through the whole table with the book open. Marks rows checked and published."""
    if not payload.i_checked_against_the_book:
        raise HTTPException(status_code=422, detail="Compare the rows with the book pages first, then confirm.")
    query: dict = {"published": {"$ne": True}}
    if payload.crop:
        query["crop"] = payload.crop
    result = db.crop_practices.update_many(
        query, {"$set": {"published": True, "verified": True, "updated_at": _now(), "updated_by": admin["_id"]}})
    log_admin_action(db, admin, "practices_published_all", "crop_practice", None,
                     f"{result.modified_count} rows published after the admin confirmed checking them; crop={payload.crop or 'all'}")
    return PublishAllOut(published=result.modified_count)


@router.post("/admin/practices/{practice_id}/publish", response_model=PracticeOut)
def publish_practice(practice_id: str, payload: PublishIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    changes: dict = {"published": payload.published, "updated_at": _now(), "updated_by": admin["_id"]}
    if payload.verified is not None:
        changes["verified"] = payload.verified
    doc = db.crop_practices.find_one_and_update({"_id": oid(practice_id, "Practice")}, {"$set": changes}, return_document=True)
    if doc is None:
        raise HTTPException(status_code=404, detail="Practice not found.")
    log_admin_action(db, admin, "practice_published" if payload.published else "practice_hidden", "crop_practice", doc["_id"],
                     f"{doc['crop']}: {doc['varieties'][:60]} (page {doc['page']})")
    return _practice_out(doc)


@router.delete("/admin/practices/{practice_id}")
def delete_practice(practice_id: str, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    doc = db.crop_practices.find_one_and_delete({"_id": oid(practice_id, "Practice")})
    if doc is None:
        raise HTTPException(status_code=404, detail="Practice not found.")
    log_admin_action(db, admin, "practice_deleted", "crop_practice", doc["_id"], f"{doc['crop']}: {doc['varieties'][:60]}")
    return {"ok": True}


# ---------------- input shops from a CSV ----------------
SHOP_COLUMNS = ("name", "district", "municipality", "products", "phone", "latitude", "longitude")


@router.post("/admin/input-shops/import", response_model=ImportOut)
def import_input_shops(payload: CsvImportIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    reader = csv.DictReader(io.StringIO(payload.csv.lstrip("﻿")))
    missing = [c for c in ("name", "district", "products") if c not in (reader.fieldnames or [])]
    if missing:
        return ImportOut(added=0, updated=0, errors=[{"line": 1, "error": f"Missing columns: {', '.join(missing)}"}])
    rows, errors = [], []
    for i, row in enumerate(reader, start=2):
        data = {k: (row.get(k) or "").strip() or None for k in SHOP_COLUMNS}
        if not any(data.values()):
            continue
        try:
            for k in ("latitude", "longitude"):
                data[k] = float(data[k]) if data[k] else None
            rows.append(InputShopIn(**data))
        except (ValueError, ValidationError) as e:
            errors.append({"line": i, "error": str(e).splitlines()[0][:200]})
    if errors:
        return ImportOut(added=0, updated=0, errors=errors)
    added = updated = 0
    for shop in rows:
        key = {"name": shop.name, "district": shop.district}
        result = db.input_shops.update_one(key, {"$set": shop.model_dump(), "$setOnInsert": {"active": True, "created_at": _now()}},
                                           upsert=True)
        if result.upserted_id:
            added += 1
        else:
            updated += 1
    log_admin_action(db, admin, "input_shops_imported", "input_shop", None, f"{added} added, {updated} updated")
    return ImportOut(added=added, updated=updated, errors=[])


# ---------------- a photo on a crop report ----------------
@router.post("/crop-reports/{report_id}/photo")
def add_report_photo(report_id: str, payload: ReportPhotoIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    report = db.crop_reports.find_one({"_id": oid(report_id, "Report"), "farmer_id": user["_id"]})
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    if report.get("photo_id"):
        raise HTTPException(status_code=409, detail="This report already has a photo.")
    try:
        data = decode_photo(payload.image_b64)
    except PhotoError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    photo_id = db.listing_photos.insert_one({
        "report_id": report["_id"], "farmer_id": user["_id"], "data": Binary(data), "size": len(data), "created_at": _now(),
    }).inserted_id
    db.crop_reports.update_one({"_id": report["_id"]}, {"$set": {"photo_id": str(photo_id), "updated_at": _now()}})
    return {"photo_id": str(photo_id)}
