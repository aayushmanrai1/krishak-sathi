"""Profile pictures (Proposed, 4 Dec 2026): ready-made pictures, own photo, remove, and who may see them."""
import base64
from datetime import datetime, timezone

import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app.avatar_rules import MAX_AVATAR_BYTES, MAX_LOOKUP_IDS, AvatarError, avatar_key, decode_avatar, preset_value, split_ids  # noqa: E402
from app.routers import avatars  # noqa: E402
from app.routers.auth import user_out  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0" + b"x" * 2000


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


# ---------------------------------------------------------------- rules

def test_keys_for_the_app():
    assert avatar_key({}) is None
    assert avatar_key({"avatar": None}) is None
    assert avatar_key({"avatar": "preset:2"}) == "preset:2"
    assert avatar_key({"avatar": "preset:9"}) is None  # not a picture the app has
    assert avatar_key({"avatar": "preset:x"}) is None
    assert avatar_key({"avatar": "photo", "avatar_v": 3}) == "photo:3"


def test_presets_1_to_4_only():
    assert preset_value(1) == "preset:1" and preset_value(4) == "preset:4"
    for bad in (0, 5, -1):
        with pytest.raises(AvatarError):
            preset_value(bad)


def test_profile_photo_must_be_a_small_jpeg():
    assert decode_avatar(b64(JPEG)) == JPEG
    with pytest.raises(AvatarError):
        decode_avatar(b64(b"\x89PNG" + b"x" * 2000))
    with pytest.raises(AvatarError, match="too large"):
        decode_avatar(b64(b"\xff\xd8\xff" + b"x" * MAX_AVATAR_BYTES))


def test_split_ids_skips_bad_and_repeated_ids():
    a, b = ObjectId(), ObjectId()
    assert split_ids(f"{a}, nope,{b},{a},,") == [a, b]
    many = ",".join(str(ObjectId()) for _ in range(MAX_LOOKUP_IDS + 10))
    assert len(split_ids(many)) == MAX_LOOKUP_IDS


# ---------------------------------------------------------------- endpoints

@pytest.fixture
def db():
    d = FakeDb()
    now = datetime.now(timezone.utc)
    for name, role, phone in [("Sita", "farmer", "1"), ("Gita", "buyer", "2"), ("Hari", "buyer", "3"),
                              ("Admin", "admin", "4"), ("Ram", "farmer", "5")]:
        d.users.insert_one({"_id": ObjectId(), "role": role, "full_name": name, "phone": "+97798000000" + phone,
                            "language": "en", "status": "active", "created_at": now})
    return d


def person(db, name):
    return next(u for u in db.users.docs if u["full_name"] == name)


def test_choose_upload_and_remove(db):
    sita = person(db, "Sita")
    out = avatars.choose_preset(avatars.PresetIn(preset=3), user=sita, db=db)
    assert out.avatar == "preset:3" and user_out(person(db, "Sita")).avatar == "preset:3"  # /api/me shows it too

    out = avatars.upload_photo(avatars.AvatarPhotoIn(image_b64=b64(JPEG)), user=person(db, "Sita"), db=db)
    assert out.avatar == "photo:2" and len(db.profile_photos.docs) == 1
    out = avatars.upload_photo(avatars.AvatarPhotoIn(image_b64=b64(JPEG + b"y")), user=person(db, "Sita"), db=db)
    assert out.avatar == "photo:3" and len(db.profile_photos.docs) == 1  # the new photo replaced the old one
    assert bytes(db.profile_photos.docs[0]["data"]) == JPEG + b"y"

    out = avatars.choose_preset(avatars.PresetIn(preset=1), user=person(db, "Sita"), db=db)
    assert out.avatar == "preset:1" and db.profile_photos.docs == []  # the photo is not kept

    avatars.upload_photo(avatars.AvatarPhotoIn(image_b64=b64(JPEG)), user=person(db, "Sita"), db=db)
    out = avatars.remove_avatar(user=person(db, "Sita"), db=db)
    assert out.avatar is None and db.profile_photos.docs == []


def test_bad_photo_is_refused(db):
    with pytest.raises(HTTPException) as e:
        avatars.upload_photo(avatars.AvatarPhotoIn(image_b64=b64(b"GIF89a" + b"x" * 2000)), user=person(db, "Sita"), db=db)
    assert e.value.status_code == 422 and person(db, "Sita").get("avatar") is None


def test_preset_number_is_checked():
    with pytest.raises(ValueError):
        avatars.PresetIn(preset=5)


def test_others_see_it_only_where_the_name_shows(db):
    sita, gita, hari, admin, ram = (person(db, n) for n in ("Sita", "Gita", "Hari", "Admin", "Ram"))
    avatars.upload_photo(avatars.AvatarPhotoIn(image_b64=b64(JPEG)), user=sita, db=db)
    avatars.choose_preset(avatars.PresetIn(preset=2), user=gita, db=db)
    avatars.choose_preset(avatars.PresetIn(preset=4), user=ram, db=db)
    ids = f"{sita['_id']},{gita['_id']},{ram['_id']}"

    def keys(viewer):
        return avatars.lookup_avatars(ids=ids, user=person(db, viewer["full_name"]), db=db).items

    # nobody shares anything yet: only my own picture, and admins see all
    assert keys(hari) == {str(sita["_id"]): None, str(gita["_id"]): None, str(ram["_id"]): None}
    assert keys(gita)[str(gita["_id"])] == "preset:2"
    assert keys(admin) == {str(sita["_id"]): "photo:1", str(gita["_id"]): "preset:2", str(ram["_id"]): "preset:4"}

    # Sita's listing is open to buyers: everyone can see her picture (her name is on the card)
    db.listings.insert_one({"farmer_id": sita["_id"], "status": "active", "quantity_c": 5000})
    db.listings.insert_one({"farmer_id": ram["_id"], "status": "closed", "quantity_c": 5000})  # closed: not shown
    assert keys(hari)[str(sita["_id"])] == "photo:1" and keys(hari)[str(ram["_id"])] is None

    # an order between Ram and Gita: they see each other, Hari still does not see Gita
    db.orders.insert_one({"farmer_id": ram["_id"], "buyer_id": gita["_id"], "status": "requested"})
    assert keys(gita)[str(ram["_id"])] == "preset:4"
    assert keys(person(db, "Ram"))[str(gita["_id"])] == "preset:2"
    assert keys(hari)[str(gita["_id"])] is None

    # a price offer works the same way
    db.offers.insert_one({"farmer_id": ram["_id"], "buyer_id": hari["_id"], "status": "open"})
    assert keys(hari)[str(ram["_id"])] == "preset:4"


def test_photo_file_follows_the_same_rule(db):
    sita, hari = person(db, "Sita"), person(db, "Hari")
    avatars.upload_photo(avatars.AvatarPhotoIn(image_b64=b64(JPEG)), user=sita, db=db)
    with pytest.raises(HTTPException) as e:
        avatars.get_avatar_photo(str(sita["_id"]), user=hari, db=db)
    assert e.value.status_code == 404
    assert avatars.get_avatar_photo(str(sita["_id"]), user=person(db, "Sita"), db=db).body == JPEG  # my own
    db.listings.insert_one({"farmer_id": sita["_id"], "status": "active", "quantity_c": 100})
    response = avatars.get_avatar_photo(str(sita["_id"]), user=hari, db=db)
    assert response.body == JPEG and response.media_type == "image/jpeg"
    with pytest.raises(HTTPException):
        avatars.get_avatar_photo("not-an-id", user=hari, db=db)
