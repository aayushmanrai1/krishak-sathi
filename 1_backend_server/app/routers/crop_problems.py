"""Crop diseases and pests from a verified book (PROPOSED, 2 Dec 2026; supervisor list item 15, "tomato first").

Rules in app/problem_rules.py. Data: 5_data_and_sources/tomato/ (Koshi Province Agriculture Diary 2083, printed pages
221-224 and 251-252; medicines checked against Nepal's registered and banned pesticide lists).
  GET  /api/problems?crop=tomato           farmers, buyers: published problems only, held medicines hidden
  GET  /api/problems?all=true              admin: every row, drafts and held medicines included
  GET  /api/problems/{id}                  one problem ('tomato-T1'); 404 for others while it is not published
  POST /api/admin/problems/load-book       admin: load the book CSVs as drafts (logged)
  POST /api/admin/problems/{id}/publish    admin: mark checked / publish / hide (logged); publishing needs "checked"
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from app.audit import log_admin_action
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.listing_schemas import Crop
from app.problem_rules import can_publish, for_reader
from app.problem_schemas import LoadBookIn, LoadBookOut, ProblemOut, ProblemPage, ProblemPublishIn
from app.scripts.load_crop_problems import load_files

router = APIRouter(prefix="/api", tags=["crop problems"])

NOTE = ("From the Koshi Province Agriculture Diary 2083 (page on every item). A guide, not a diagnosis: confirm with your "
        "agriculture office or agrovet. Read the label, wear gloves and a mask when spraying, and keep children and animals away.")


def _out(d: dict, admin: bool) -> ProblemOut:
    d = for_reader(d, admin)
    return ProblemOut(
        id=d["key"], crop=d["crop"], ref=d["ref"], kind=d["kind"], name_ne=d["name_ne"], name_en=d.get("name_en"),
        symptoms_ne=d.get("symptoms_ne"), symptoms_en=d.get("symptoms_en"), cause_en=d.get("cause_en"),
        damage_en=d.get("damage_en"), care_ne=d.get("care_ne"), care_en=d.get("care_en"), biological_ne=d.get("biological_ne"),
        page=d["page"], pdf_page=d.get("pdf_page"), source=d["source"], book_table=d.get("book_table"),
        check_note=d.get("check_note"), medicines=d.get("medicines", []), verified=d.get("verified", False),
        published=d.get("published", False),
    )


def _order(d: dict) -> tuple:
    ref = d.get("ref", "")
    digits = "".join(ch for ch in ref if ch.isdigit())
    return d.get("crop", ""), int(digits) if digits else 999, ref


@router.get("/problems", response_model=ProblemPage)
def list_problems(
    crop: Crop | None = None,
    show_all: bool = Query(default=False, alias="all", description="Admin: include drafts and held medicines"),
    user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    admin = user["role"] == "admin" and show_all
    query: dict = {}
    if crop:
        query["crop"] = crop
    if not admin:
        query["published"] = True
    docs = sorted(db.crop_problems.find(query), key=_order)
    return ProblemPage(items=[_out(d, admin) for d in docs], note=NOTE)


@router.get("/problems/{key}", response_model=ProblemOut)
def get_problem(key: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    admin = user["role"] == "admin"
    query: dict = {"key": key}
    if not admin:
        query["published"] = True
    doc = db.crop_problems.find_one(query)
    if doc is None:
        raise HTTPException(status_code=404, detail="This advice is not published yet.")
    return _out(doc, admin)


@router.post("/admin/problems/load-book", response_model=LoadBookOut)
def load_book(payload: LoadBookIn, admin: dict = Depends(require_roles("admin")), db: Database = Depends(get_db)):
    out = load_files(db, update=payload.update, by=admin["_id"])
    if not out["errors"]:
        log_admin_action(db, admin, "problems_loaded", "crop_problem", None,
                         f"{out['added']} added, {out['replaced']} replaced, {out['unchanged']} unchanged "
                         f"(Koshi Krishi Diary 2083, tomato)")
    return LoadBookOut(**out)


@router.post("/admin/problems/{key}/publish", response_model=ProblemOut)
def publish_problem(key: str, payload: ProblemPublishIn, admin: dict = Depends(require_roles("admin")),
                    db: Database = Depends(get_db)):
    doc = db.crop_problems.find_one({"key": key})
    if doc is None:
        raise HTTPException(status_code=404, detail="Problem not found.")
    verified = doc.get("verified", False) if payload.verified is None else payload.verified
    if not can_publish(verified, payload.published):
        raise HTTPException(status_code=422, detail="Check this item against the book page first, then publish it.")
    changes = {"published": payload.published, "verified": verified, "updated_at": datetime.now(timezone.utc),
               "updated_by": admin["_id"]}
    db.crop_problems.update_one({"key": key}, {"$set": changes})
    log_admin_action(db, admin, "problem_published" if payload.published else "problem_hidden", "crop_problem", key,
                     f"{doc['name_ne']} (page {doc['page']}); checked={verified}")
    return _out({**doc, **changes}, True)
