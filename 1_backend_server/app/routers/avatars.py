"""Profile pictures (PROPOSED, 4 Dec 2026; rules in app/avatar_rules.py).

PUT    /api/me/avatar/preset     choose a ready-made picture {"preset": 1-4}        -> my user details
PUT    /api/me/avatar/photo      upload my own photo {"image_b64": small JPEG}       -> my user details
DELETE /api/me/avatar            no picture (the app shows my initials again)         -> my user details
GET    /api/avatars?ids=a,b,c    the picture keys of people whose names I can already see
GET    /api/users/{id}/avatar    that person's uploaded photo (JPEG), same rule

Any logged-in person (farmer, buyer/shop owner or admin) can set their own picture. Other people see it only where
the name already shows: a farmer with a listing open to buyers, or the other side of an order or price offer I am
in. Admins can see everyone's. For anyone else the answer is "no picture" (the app shows initials), so the lookup
cannot be used to find out who has an account.
"""
from datetime import datetime, timezone

from bson import Binary, ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.auth_schemas import UserOut
from app.avatar_rules import MAX_AVATAR_B64, MAX_LOOKUP_IDS, PRESETS, AvatarError, avatar_key, decode_avatar, preset_value, split_ids
from app.database import get_db
from app.deps import get_current_user
from app.routers.auth import user_out

router = APIRouter(prefix="/api", tags=["profile pictures"])


class PresetIn(BaseModel):
    preset: int = Field(ge=1, le=len(PRESETS), description="Which ready-made picture, 1 to 4")


class AvatarPhotoIn(BaseModel):
    image_b64: str = Field(min_length=100, max_length=MAX_AVATAR_B64, description="A small JPEG (the app makes it 400 px)")


class AvatarLookupOut(BaseModel):
    items: dict[str, str | None] = Field(description='user id -> "preset:N", "photo:V" or null (show initials)')


def _save(db: Database, user: dict, value: str | None) -> UserOut:
    """Store the new choice and count the change (the count makes phones fetch a new photo instead of a cached one)."""
    stamp = datetime.now(timezone.utc)
    db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"avatar": value, "avatar_v": int(user.get("avatar_v") or 0) + 1, "updated_at": stamp}},
    )
    return user_out(db.users.find_one({"_id": user["_id"]}))


@router.put("/me/avatar/preset", response_model=UserOut)
def choose_preset(payload: PresetIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    try:
        value = preset_value(payload.preset)
    except AvatarError as error:
        raise HTTPException(status_code=422, detail=str(error))
    db.profile_photos.delete_one({"_id": user["_id"]})  # an old uploaded photo is not kept
    return _save(db, user, value)


@router.put("/me/avatar/photo", response_model=UserOut)
def upload_photo(payload: AvatarPhotoIn, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    try:
        data = decode_avatar(payload.image_b64)
    except AvatarError as error:
        raise HTTPException(status_code=422, detail=str(error))
    # One photo per person: _id is the user's own id, so a new photo replaces the old one.
    db.profile_photos.update_one(
        {"_id": user["_id"]},
        {"$set": {"data": Binary(data), "size": len(data), "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    return _save(db, user, "photo")


@router.delete("/me/avatar", response_model=UserOut)
def remove_avatar(user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    db.profile_photos.delete_one({"_id": user["_id"]})
    return _save(db, user, None)


def visible_ids(db: Database, viewer: dict, ids: list[ObjectId]) -> set[ObjectId]:
    """Which of [ids] the viewer may see a picture of (where the name already shows)."""
    if not ids:
        return set()
    if viewer.get("role") == "admin":
        return set(ids)
    me = viewer["_id"]
    seen = {i for i in ids if i == me}
    # farmers with a listing open to buyers (the listing card shows the farmer's name)
    for doc in db.listings.find({"farmer_id": {"$in": ids}, "status": "active"}, {"farmer_id": 1, "quantity_c": 1}):
        if "quantity_c" in doc:
            seen.add(doc["farmer_id"])
    # the other side of my orders and price offers
    for collection in (db.orders, db.offers):
        for doc in collection.find({"farmer_id": me, "buyer_id": {"$in": ids}}, {"buyer_id": 1}):
            seen.add(doc["buyer_id"])
        for doc in collection.find({"buyer_id": me, "farmer_id": {"$in": ids}}, {"farmer_id": 1}):
            seen.add(doc["farmer_id"])
    return seen


@router.get("/avatars", response_model=AvatarLookupOut)
def lookup_avatars(
    ids: str = Query(max_length=MAX_LOOKUP_IDS * 26, description="User ids, comma-separated"),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    wanted = split_ids(ids)
    allowed = visible_ids(db, user, wanted)
    found = {
        doc["_id"]: avatar_key(doc)
        for doc in db.users.find({"_id": {"$in": [i for i in wanted if i in allowed]}}, {"avatar": 1, "avatar_v": 1})
    }
    return AvatarLookupOut(items={str(i): found.get(i) for i in wanted})


@router.get("/users/{user_id}/avatar")
def get_avatar_photo(user_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    try:
        target = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(status_code=404, detail="Picture not found.")
    photo = db.profile_photos.find_one({"_id": target}) if target in visible_ids(db, user, [target]) else None
    if photo is None:
        raise HTTPException(status_code=404, detail="Picture not found.")
    return Response(content=bytes(photo["data"]), media_type="image/jpeg",
                    headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
