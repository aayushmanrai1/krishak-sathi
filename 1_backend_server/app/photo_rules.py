"""Rules for listing photos. The app shrinks every photo to a small JPEG before sending; the server re-checks it.

Photos are kept in MongoDB (collection `listing_photos`), at most MAX_PHOTOS per listing.
"""
import base64
import binascii

MAX_PHOTOS = 5  # 3 until 3 Dec 2026; the student chose 5 photos instead of videos (Atlas free tier is only 512 MB)
MAX_BYTES = 250_000          # one stored photo
MAX_B64_CHARS = 340_000      # 250 000 bytes as base64 is about 333 400 characters


class PhotoError(ValueError):
    pass


def decode_photo(image_b64: str, max_bytes: int = MAX_BYTES) -> bytes:
    """Return the JPEG bytes, or raise PhotoError with a sentence a farmer can understand.
    [max_bytes] is smaller for profile pictures (app/avatar_rules.py, 4 Dec 2026)."""
    try:
        data = base64.b64decode(image_b64, validate=True)
    except (binascii.Error, ValueError):
        raise PhotoError("The photo could not be read. Please choose another photo.")
    if len(data) < 200:
        raise PhotoError("The photo is empty or too small.")
    if len(data) > max_bytes:
        raise PhotoError("The photo is too large. Please choose a smaller photo.")
    if not data.startswith(b"\xff\xd8\xff"):   # JPEG signature; the app always converts to JPEG
        raise PhotoError("Only JPEG photos are accepted.")
    return data


# Photos come WITH the harvest (Proposed, the student's request of 4 Dec 2026): the farmer adds them on the new
# harvest form, and a harvest is shown to buyers only with at least one photo. A draft may have none.
MIN_PHOTOS_TO_PUBLISH = 1


def publish_photo_problem(photo_count: int) -> str | None:
    """Why a harvest with [photo_count] photos cannot be shown to buyers (published or resumed), or None."""
    if photo_count < MIN_PHOTOS_TO_PUBLISH:
        return "Add at least one photo of the harvest before publishing. You can save it as a draft without photos."
    return None


def remove_photo_problem(status: str, photo_count: int) -> str | None:
    """Why the farmer cannot remove a photo now, or None: buyers must never see a harvest without a photo."""
    if status == "active" and photo_count <= MIN_PHOTOS_TO_PUBLISH:
        return "A published harvest needs at least one photo. Add another photo first, or pause the harvest."
    return None
