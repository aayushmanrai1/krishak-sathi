"""Harvest listings: farmers publish produce, buyers browse it.

POST  /api/listings              farmer: create (draft, or publish now) with its photos (`photos`, 1 to 5 to publish)
GET   /api/listings              any logged-in user: browse ACTIVE listings with filters
GET   /api/listings/mine         farmer: my own listings in every status
GET   /api/listings/{id}         logged-in: one listing (non-active ones only for owner/admin)
PATCH /api/listings/{id}         owner farmer: edit
POST  /api/listings/{id}/status  owner farmer or admin: publish / pause / close (active needs at least one photo)

Quantities are stored as whole hundredths (quantity_c, reserved_c, sold_c, remaining_c) and the
price also as paisa (price_paisa), so stock arithmetic is exact. Invariant:
    quantity_c = remaining_c + reserved_c + sold_c
Orders (routers/orders.py) move stock between remaining -> reserved -> sold.
Photos: see routers/photos.py (stored in MongoDB, max 5 per listing since 3 Dec 2026; 3 before).
Each listing also carries the farmer's rating from buyers (farmer_stars, farmer_ratings; Proposed, 3 Dec 2026).
"""
import re
from datetime import datetime, timezone

from bson import Binary, ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo import ReturnDocument
from pymongo.database import Database

from app.database import get_db
from app.deps import get_current_user, require_roles
from app.listing_rules import approximate, can_transition
from app.routers.offers import end_offers_of_listing
from app.money import from_hundredths, to_hundredths
from app.photo_rules import PhotoError, decode_photo, publish_photo_problem
from app.listing_schemas import (
    ChangeableStatus,
    Crop,
    ListingCreate,
    ListingOut,
    ListingPage,
    ListingUpdate,
    PhotoInfo,
    StatusChange,
)

router = APIRouter(prefix="/api/listings", tags=["listings"])


def _oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=404, detail="Listing not found.")


def _photo_time(photo_id):
    """A MongoDB id holds the moment it was made, so a photo's id tells when it was added (no extra field needed)."""
    try:
        return ObjectId(str(photo_id)).generation_time
    except (InvalidId, TypeError):
        return None


def farmer_ratings(db: Database, farmer_ids) -> dict:
    """{farmer_id: (average stars, count)} from buyers' visible ratings, for a page of listings in one query."""
    ids = list({i for i in farmer_ids})
    if not ids:
        return {}
    rows = db.ratings.aggregate([
        {"$match": {"ratee_id": {"$in": ids}, "hidden": False}},
        {"$group": {"_id": "$ratee_id", "avg": {"$avg": "$stars"}, "n": {"$sum": 1}}},
    ])
    return {r["_id"]: (round(r["avg"], 1), r["n"]) for r in rows}


def with_farmer_ratings(db: Database, docs: list[dict], outs: list[ListingOut]) -> list[ListingOut]:
    found = farmer_ratings(db, [d["farmer_id"] for d in docs])
    for doc, out in zip(docs, outs):
        if doc["farmer_id"] in found:
            out.farmer_stars, out.farmer_ratings = found[doc["farmer_id"]]
    return outs


def to_out(doc: dict, viewer: dict) -> ListingOut:
    privileged = viewer["role"] == "admin" or doc["farmer_id"] == viewer["_id"]
    lat, lng = doc.get("latitude"), doc.get("longitude")
    approximate_only = False
    if lat is not None and lng is not None and not privileged and not doc.get("share_exact_location"):
        lat, lng = approximate(lat, lng)
        approximate_only = True
    return ListingOut(
        id=str(doc["_id"]),
        farmer_id=str(doc["farmer_id"]),
        farmer_name=doc["farmer_name"],
        crop=doc["crop"],
        variety=doc.get("variety"),
        quantity=from_hundredths(doc["quantity_c"]),
        quantity_reserved=from_hundredths(doc["reserved_c"]),
        quantity_sold=from_hundredths(doc["sold_c"]),
        quantity_remaining=from_hundredths(doc["remaining_c"]),
        unit=doc["unit"],
        price_per_unit=doc["price_per_unit"],
        ready_date=doc["ready_date"],
        district=doc["district"],
        municipality=doc.get("municipality"),
        ward=doc.get("ward") if privileged else None,
        latitude=lat,
        longitude=lng,
        location_is_approximate=approximate_only,
        notes=doc.get("notes"),
        photo_ids=[str(p) for p in doc.get("photo_ids", [])],
        photos=[PhotoInfo(id=str(p), added_at=_photo_time(p)) for p in doc.get("photo_ids", [])],
        status=doc["status"],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.post("", response_model=ListingOut, status_code=201)
def create_listing(
    payload: ListingCreate,
    user: dict = Depends(require_roles("farmer")),
    db: Database = Depends(get_db),
):
    # Photos come with the harvest (Proposed, 4 Dec 2026): all are checked before anything is saved, and a harvest is
    # published only with at least one photo.
    try:
        photos = [decode_photo(p) for p in payload.photos]
    except PhotoError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if payload.publish and (problem := publish_photo_problem(len(photos))):
        raise HTTPException(status_code=422, detail=problem)
    now = datetime.now(timezone.utc)
    listing_id = ObjectId()
    photo_ids = [ObjectId() for _ in photos]
    for pid, data in zip(photo_ids, photos):  # photos first, so the listing never points at a missing photo
        db.listing_photos.insert_one({
            "_id": pid, "listing_id": listing_id, "farmer_id": user["_id"], "data": Binary(data),
            "size": len(data), "created_at": now,
        })
    doc = payload.model_dump(exclude={"publish", "quantity", "photos"})
    quantity_c = to_hundredths(payload.quantity)
    doc.update(
        farmer_id=user["_id"],
        farmer_name=user["full_name"],  # copied at creation; later name changes do not rewrite it
        quantity_c=quantity_c,
        reserved_c=0,
        sold_c=0,
        remaining_c=quantity_c,
        price_paisa=to_hundredths(payload.price_per_unit),
        status="active" if payload.publish else "draft",
        photo_ids=[str(pid) for pid in photo_ids],
        created_at=now,
        updated_at=now,
        _id=listing_id,
    )
    db.listings.insert_one(doc)
    return to_out(doc, user)


@router.get("", response_model=ListingPage)
def browse_listings(
    crop: Crop | None = None,
    district: str | None = Query(default=None, max_length=60),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
    skip: int = Query(default=0, ge=0),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    query: dict = {
        "status": "active",
        "remaining_c": {"$gt": 0},  # something still left to order
    }
    if crop:
        query["crop"] = crop
    if district and district.strip():
        query["district"] = {"$regex": f"^{re.escape(district.strip())}$", "$options": "i"}
    price: dict = {}
    if min_price is not None:
        price["$gte"] = min_price
    if max_price is not None:
        price["$lte"] = max_price
    if price:
        query["price_per_unit"] = price

    total = db.listings.count_documents(query)
    docs = list(db.listings.find(query).sort("created_at", -1).skip(skip).limit(limit))
    items = with_farmer_ratings(db, docs, [to_out(d, user) for d in docs])
    return ListingPage(total=total, limit=limit, skip=skip, items=items)


@router.get("/mine", response_model=ListingPage)
def my_listings(
    limit: int = Query(default=50, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles("farmer")),
    db: Database = Depends(get_db),
):
    query = {"farmer_id": user["_id"], "quantity_c": {"$exists": True}}
    total = db.listings.count_documents(query)
    docs = db.listings.find(query).sort("created_at", -1).skip(skip).limit(limit)
    return ListingPage(total=total, limit=limit, skip=skip, items=[to_out(d, user) for d in docs])


def _load_visible(db: Database, listing_id: str, user: dict) -> dict:
    doc = db.listings.find_one({"_id": _oid(listing_id)})
    if doc is None or "quantity_c" not in doc:  # old test records from before the exact-number format
        raise HTTPException(status_code=404, detail="Listing not found.")
    owner_or_admin = user["role"] == "admin" or doc["farmer_id"] == user["_id"]
    if doc["status"] != "active" and not owner_or_admin:
        raise HTTPException(status_code=404, detail="Listing not found.")  # do not reveal drafts
    return doc


@router.get("/{listing_id}", response_model=ListingOut)
def get_listing(listing_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    doc = _load_visible(db, listing_id, user)
    return with_farmer_ratings(db, [doc], [to_out(doc, user)])[0]


@router.patch("/{listing_id}", response_model=ListingOut)
def edit_listing(
    listing_id: str,
    payload: ListingUpdate,
    user: dict = Depends(require_roles("farmer")),
    db: Database = Depends(get_db),
):
    doc = _load_visible(db, listing_id, user)
    if doc["farmer_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="You can only edit your own listings.")
    if doc["status"] == "closed":
        raise HTTPException(status_code=409, detail="A closed listing cannot be edited.")

    changes = payload.model_dump(exclude_unset=True)
    # The filter pins the stock numbers we read, so an order arriving meanwhile makes this fail safely.
    flt: dict = {
        "_id": doc["_id"],
        "status": doc["status"],
        "reserved_c": doc["reserved_c"],
        "sold_c": doc["sold_c"],
    }
    if "quantity" in changes:
        new_c = to_hundredths(changes.pop("quantity"))
        if new_c < doc["reserved_c"] + doc["sold_c"]:
            raise HTTPException(
                status_code=409, detail="Quantity cannot be lower than what is already reserved or sold."
            )
        changes["quantity_c"] = new_c
        changes["remaining_c"] = new_c - doc["reserved_c"] - doc["sold_c"]
    if "price_per_unit" in changes:
        changes["price_paisa"] = to_hundredths(changes["price_per_unit"])
    if ("crop" in changes or "unit" in changes) and (doc["reserved_c"] > 0 or doc["sold_c"] > 0):
        raise HTTPException(
            status_code=409, detail="Crop and unit cannot change once there are orders on this listing."
        )
    changes["updated_at"] = datetime.now(timezone.utc)

    updated = db.listings.find_one_and_update(flt, {"$set": changes}, return_document=ReturnDocument.AFTER)
    if updated is None:
        raise HTTPException(status_code=409, detail="The listing changed while you were editing. Reload and try again.")
    return to_out(updated, user)


@router.post("/{listing_id}/status", response_model=ListingOut)
def change_status(
    listing_id: str,
    payload: StatusChange,
    user: dict = Depends(require_roles("farmer", "admin")),
    db: Database = Depends(get_db),
):
    doc = _load_visible(db, listing_id, user)
    if user["role"] != "admin" and doc["farmer_id"] != user["_id"]:
        raise HTTPException(status_code=403, detail="You can only change your own listings.")
    new_status: ChangeableStatus = payload.status
    if not can_transition(doc["status"], new_status):
        raise HTTPException(status_code=409, detail=f"A {doc['status']} listing cannot become {new_status}.")
    if new_status == "active" and (problem := publish_photo_problem(len(doc.get("photo_ids", [])))):
        raise HTTPException(status_code=409, detail=problem)  # buyers never see a harvest without a photo
    updated = db.listings.find_one_and_update(
        {"_id": doc["_id"], "status": doc["status"]},
        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        raise HTTPException(status_code=409, detail="The listing changed meanwhile. Reload and try again.")
    if new_status == "closed":  # price offers on a closed listing end too (3 Dec 2026)
        end_offers_of_listing(db, updated["_id"])
    return to_out(updated, user)
