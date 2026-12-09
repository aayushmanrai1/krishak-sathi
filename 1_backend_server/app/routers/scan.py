"""Scan a crop leaf (PROPOSED).

GET  /api/scan/status   farmer: is a model installed, which crops it knows
POST /api/scan          farmer: send one leaf photo (base64 JPEG) -> best guesses. The photo is NOT stored.
                        With crop=tomato the tomato-only model answers when it is installed (2 Dec 2026).
                        Tomato only since 8 Dec 2026: no crop means tomato; any other crop gets 422.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.deps import require_roles
from app.photo_rules import MAX_B64_CHARS, PhotoError, decode_photo
from app.problem_rules import book_key_for_scan
from app.scan_engine import ScanError, allow_scan, engine_for, scan_crop, scan_status

router = APIRouter(prefix="/api/scan", tags=["scan"])

class ScanIn(BaseModel):
    image_b64: str = Field(min_length=100, max_length=MAX_B64_CHARS)
    crop: str | None = Field(default=None, pattern=r"^[a-z_]{2,20}$")


class Guess(BaseModel):
    crop: str
    condition: str
    confidence: float
    healthy: bool
    book_key: str | None = None   # the book's advice for this label ('tomato-T1'), if the book has any (2 Dec 2026)


class ScanOut(BaseModel):
    verdict: str   # likely | unsure | not_sure
    predictions: list[Guess]
    test_accuracy: float | None = None
    model: str | None = None   # which model answered: crop_scan (all crops) or tomato_scan


class StatusOut(BaseModel):
    ready: bool
    reason: str | None = None
    crops: list[str]


@router.get("/status", response_model=StatusOut)
def scan_status_route(user: dict = Depends(require_roles("farmer"))):
    return StatusOut(**scan_status())


@router.post("", response_model=ScanOut)
def scan(payload: ScanIn, user: dict = Depends(require_roles("farmer"))):
    try:
        crop = scan_crop(payload.crop)   # tomato only (8 Dec 2026)
    except ScanError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    try:
        jpeg = decode_photo(payload.image_b64)
    except PhotoError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    engine = engine_for(crop)
    if not engine.status()["ready"]:
        raise HTTPException(status_code=503, detail="Scanning is not ready yet.")
    if not allow_scan(str(user["_id"])):
        raise HTTPException(status_code=429, detail="Too many scans. Please try again in an hour.")
    try:
        out = engine.predict(jpeg, crop)   # the photo lives only in memory during this call
        for p in out["predictions"]:
            p["book_key"] = book_key_for_scan(p["crop"], p["condition"])
        return ScanOut(**out)
    except ScanError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
