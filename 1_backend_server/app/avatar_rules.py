"""Rules for profile pictures (PROPOSED, 4 Dec 2026). Plain Python, no FastAPI, so it is easy to test.

A person either
- picks one of the ready-made pictures that ship inside the app (stored as the text "preset:1" .. "preset:4";
  the pictures themselves are drawn by the app, lib/widgets/avatar_art.dart, so they cost no database space), or
- uploads their own photo. The app shrinks it to at most 400 x 400 pixels as a JPEG (usually 20-40 KB) and the
  server keeps ONE photo per person in the `profile_photos` collection (a new photo replaces the old one), so the
  free 512 MB Atlas database is not filled up, or
- has none: the app then shows the first letters of their name, as before.

On the user record: `avatar` is None, "preset:N" or "photo", and `avatar_v` counts changes. The key sent to the app
is "preset:N", "photo:V" (V changes with every new photo, so phones do not keep showing an old cached one) or None.
"""
from bson import ObjectId
from bson.errors import InvalidId

from app.photo_rules import PhotoError, decode_photo

# The ready-made pictures. The numbers are stored; the names are only for people reading the code.
PRESETS = {1: "farmer with a hat", 2: "vegetable basket", 3: "leaf", 4: "tractor"}

MAX_AVATAR_BYTES = 60_000   # one stored profile photo (the app aims for 400 px; listing photos may be 250 000)
MAX_AVATAR_B64 = 82_000     # 60 000 bytes as base64 is 80 000 characters
MAX_LOOKUP_IDS = 60         # people asked about in one GET /api/avatars call (one screen of cards)


class AvatarError(ValueError):
    pass


def avatar_key(user: dict) -> str | None:
    """What the app needs to draw this person's picture, or None for initials."""
    value = user.get("avatar")
    if isinstance(value, str) and value.startswith("preset:"):
        try:
            number = int(value.split(":", 1)[1])
        except ValueError:
            return None
        return value if number in PRESETS else None
    if value == "photo":
        return f"photo:{int(user.get('avatar_v') or 0)}"
    return None


def preset_value(number: int) -> str:
    if number not in PRESETS:
        raise AvatarError(f"Choose one of the ready-made pictures 1 to {len(PRESETS)}.")
    return f"preset:{number}"


def decode_avatar(image_b64: str) -> bytes:
    """The JPEG bytes of a profile photo, or AvatarError with a sentence a farmer can understand."""
    try:
        return decode_photo(image_b64, max_bytes=MAX_AVATAR_BYTES)
    except PhotoError as error:
        raise AvatarError(str(error)) from None


def split_ids(text: str) -> list[ObjectId]:
    """'a,b,c' -> the valid user ids, each once, in order, at most MAX_LOOKUP_IDS. Bad ids are skipped."""
    seen: list[ObjectId] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            oid = ObjectId(part)
        except (InvalidId, TypeError):
            continue
        if oid not in seen:
            seen.append(oid)
        if len(seen) >= MAX_LOOKUP_IDS:
            break
    return seen
