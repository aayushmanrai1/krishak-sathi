"""Crop photos for listings (PROPOSED feature).

POST   /api/listings/{id}/photos            owner farmer: add one photo (base64 JPEG), up to 5 (3 before 3 Dec 2026)
DELETE /api/listings/{id}/photos/{photo_id} owner farmer: remove a photo (not the last one of a published harvest)
Since 4 Dec 2026 the first photos usually come WITH the harvest (POST /api/listings, field `photos`).
GET    /api/photos/{photo_id}               logged-in: the photo (drafts only for owner/admin)
"""
from datetime import datetime, timezone

from bson import Binary, ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.database import get_db
from app.deps import get_current_user, require_roles
from app.photo_rules import MAX_B64_CHARS, MAX_PHOTOS, PhotoError, decode_photo, remove_photo_problem

router = APIRouter(prefix="/api", tags=["photos"])


class PhotoIn(BaseModel):
    image_b64: str = Field(min_length=100, max_length=MAX_B64_CHARS)


class PhotoOut(BaseModel):
    id: str
    photo_ids: list[str]


def _oid(value: str, what: str = "Listing") -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=404, detail=f"{what} not found.")


def _own_listing(db: Database, listing_id: str, user: dict) -> dict:
    doc = db.listings.find_one({"_id": _oid(listing_id), "farmer_id": user["_id"]})
    if doc is None or "quantity_c" not in doc:
        raise HTTPException(status_code=404, detail="Listing not found.")
    return doc


@router.post("/listings/{listing_id}/photos", response_model=PhotoOut, status_code=201)
def add_photo(listing_id: str, payload: PhotoIn, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    listing = _own_listing(db, listing_id, user)
    if listing["status"] == "closed":
        raise HTTPException(status_code=409, detail="A closed listing cannot be changed.")
    try:
        data = decode_photo(payload.image_b64)
    except PhotoError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    photo_id = db.listing_photos.insert_one({
        "listing_id": listing["_id"], "farmer_id": user["_id"], "data": Binary(data),
        "size": len(data), "created_at": datetime.now(timezone.utc),
    }).inserted_id
    # The filter keeps the limit even if two uploads arrive together.
    ok = db.listings.update_one(
        {"_id": listing["_id"], f"photo_ids.{MAX_PHOTOS - 1}": {"$exists": False}},
        {"$push": {"photo_ids": str(photo_id)}, "$set": {"updated_at": datetime.now(timezone.utc)}},
    ).modified_count
    if not ok:
        db.listing_photos.delete_one({"_id": photo_id})
        raise HTTPException(status_code=409, detail=f"A listing can have at most {MAX_PHOTOS} photos. Remove one first.")
    fresh = db.listings.find_one({"_id": listing["_id"]})
    return PhotoOut(id=str(photo_id), photo_ids=[str(p) for p in fresh.get("photo_ids", [])])


@router.delete("/listings/{listing_id}/photos/{photo_id}", response_model=PhotoOut)
def remove_photo(listing_id: str, photo_id: str, user: dict = Depends(require_roles("farmer")), db: Database = Depends(get_db)):
    listing = _own_listing(db, listing_id, user)
    if photo_id in listing.get("photo_ids", []) and (
        problem := remove_photo_problem(listing["status"], len(listing.get("photo_ids", [])))
    ):
        raise HTTPException(status_code=409, detail=problem)
    result = db.listings.update_one({"_id": listing["_id"], "photo_ids": photo_id}, {"$pull": {"photo_ids": photo_id}})
    if not result.modified_count:
        raise HTTPException(status_code=404, detail="Photo not found.")
    db.listing_photos.delete_one({"_id": _oid(photo_id, "Photo"), "listing_id": listing["_id"]})
    fresh = db.listings.find_one({"_id": listing["_id"]})
    return PhotoOut(id=photo_id, photo_ids=[str(p) for p in fresh.get("photo_ids", [])])


@router.get("/photos/{photo_id}")
def get_photo(photo_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    photo = db.listing_photos.find_one({"_id": _oid(photo_id, "Photo")})
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found.")
    if photo.get("report_id") is not None:  # photo on a crop report (25 Nov 2026): its farmer and admins only
        if user["role"] != "admin" and photo["farmer_id"] != user["_id"]:
            raise HTTPException(status_code=404, detail="Photo not found.")
        return Response(content=bytes(photo["data"]), media_type="image/jpeg",
                        headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
    listing = db.listings.find_one({"_id": photo["listing_id"]}, {"status": 1, "farmer_id": 1})
    owner_or_admin = user["role"] == "admin" or (listing and listing["farmer_id"] == user["_id"])
    if listing is None or (listing["status"] != "active" and not owner_or_admin):
        raise HTTPException(status_code=404, detail="Photo not found.")
    return Response(content=bytes(photo["data"]), media_type="image/jpeg",
                    headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
