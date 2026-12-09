"""Buyer / shop-owner shops with a location.

GET    /api/me/shops              buyer: all my shops (main shop first), the main shop's id, the most I may keep
POST   /api/me/shops              buyer: add a shop (the first one becomes the main shop)
PUT    /api/me/shops/{id}         buyer: change one shop
DELETE /api/me/shops/{id}         buyer: remove one shop (if it was the main one, the oldest other shop becomes main)
POST   /api/me/shops/{id}/main    buyer: make this the main shop (Near me, Road distance and the map start from it)
PUT    /api/me/shop               buyer: change the main shop, or save the first shop (older app screens use this)
GET    /api/me/shop               buyer: the main shop

Status: PROPOSED baseline (the synopsis lists the Buyer/Shop Owner role and map-based discovery). Several shops per
buyer: PROPOSED, added 4 Dec 2026 at the student's request (rules: app/shop_rules.py). Only the owner reads the exact
shop location; farmers see each shop about 1 km from its real place, never the phone number.
"""
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.database import get_db
from app.deps import require_roles
from app.orders_core import now, oid
from app.shop_rules import MAX_SHOPS, in_order, pick_main, shops_of
from app.shop_schemas import ShopIn, ShopList, ShopOut

router = APIRouter(prefix="/api/me", tags=["shops"])


def _out(doc: dict, main: dict | None) -> ShopOut:
    return ShopOut(
        id=str(doc["_id"]), is_main=main is not None and doc["_id"] == main["_id"],
        shop_name=doc["shop_name"], district=doc["district"], municipality=doc.get("municipality"),
        address_note=doc.get("address_note"), latitude=doc.get("latitude"), longitude=doc.get("longitude"),
        updated_at=doc["updated_at"],
    )


def _list(shops: list[dict]) -> ShopList:
    main = pick_main(shops)
    return ShopList(
        items=[_out(d, main) for d in in_order(shops)], main_id=str(main["_id"]) if main else None, max_shops=MAX_SHOPS,
    )


def _mark_main(db: Database, buyer_id, shop_id) -> None:
    """Exactly one main shop: this one."""
    db.shops.update_many({"buyer_id": buyer_id, "is_main": True}, {"$set": {"is_main": False}})
    db.shops.update_one({"_id": shop_id}, {"$set": {"is_main": True}})


def _mine(db: Database, user: dict, shop_id: str) -> dict:
    doc = db.shops.find_one({"_id": oid(shop_id, "Shop"), "buyer_id": user["_id"]})
    if doc is None:
        raise HTTPException(status_code=404, detail="Shop not found.")
    return doc


def _add(db: Database, user: dict, payload: ShopIn) -> dict:
    shops = shops_of(db, user["_id"])
    if len(shops) >= MAX_SHOPS:
        raise HTTPException(status_code=409, detail=f"You can keep at most {MAX_SHOPS} shops. Remove one first.")
    stamp = now()
    doc = {"_id": ObjectId(), **payload.model_dump(), "buyer_id": user["_id"], "created_at": stamp, "updated_at": stamp,
           "is_main": not shops}
    db.shops.insert_one(doc)
    old_main = pick_main(shops)
    if old_main is not None and not old_main.get("is_main"):
        _mark_main(db, user["_id"], old_main["_id"])  # an older shop without the mark keeps being the main one
    return doc


def _change(db: Database, doc: dict, payload: ShopIn) -> dict:
    fields = {**payload.model_dump(), "updated_at": now()}
    db.shops.update_one({"_id": doc["_id"]}, {"$set": fields})
    return {**doc, **fields}


# ---------------- several shops (4 Dec 2026) ----------------
@router.get("/shops", response_model=ShopList)
def list_shops(user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    return _list(shops_of(db, user["_id"]))


@router.post("/shops", response_model=ShopOut, status_code=201)
def add_shop(payload: ShopIn, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    doc = _add(db, user, payload)
    return _out(doc, pick_main(shops_of(db, user["_id"])))


@router.put("/shops/{shop_id}", response_model=ShopOut)
def change_shop(shop_id: str, payload: ShopIn, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    doc = _change(db, _mine(db, user, shop_id), payload)
    return _out(doc, pick_main(shops_of(db, user["_id"])))


@router.delete("/shops/{shop_id}", response_model=ShopList)
def remove_shop(shop_id: str, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    """Remove one shop. Orders and messages are not touched (they never pointed at a shop)."""
    doc = _mine(db, user, shop_id)
    was_main = pick_main(shops_of(db, user["_id"]))["_id"] == doc["_id"]
    db.shops.delete_one({"_id": doc["_id"], "buyer_id": user["_id"]})
    left = shops_of(db, user["_id"])
    if was_main and left:
        _mark_main(db, user["_id"], pick_main(left)["_id"])  # none is marked now, so this is the oldest one
        left = shops_of(db, user["_id"])
    return _list(left)


@router.post("/shops/{shop_id}/main", response_model=ShopList)
def set_main_shop(shop_id: str, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    doc = _mine(db, user, shop_id)
    _mark_main(db, user["_id"], doc["_id"])
    return _list(shops_of(db, user["_id"]))


# ---------------- the main shop (the older one-shop endpoints, still used by Home) ----------------
@router.put("/shop", response_model=ShopOut)
def save_shop(payload: ShopIn, user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    main = pick_main(shops_of(db, user["_id"]))
    doc = _change(db, main, payload) if main else _add(db, user, payload)
    return _out(doc, doc)


@router.get("/shop", response_model=ShopOut)
def my_shop(user: dict = Depends(require_roles("buyer")), db: Database = Depends(get_db)):
    main = pick_main(shops_of(db, user["_id"]))
    if main is None:
        raise HTTPException(status_code=404, detail="You have not set up your shop yet.")
    return _out(main, main)
