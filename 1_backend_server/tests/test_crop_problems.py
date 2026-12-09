"""Tomato diseases and pests from the Krishi Diary: reading the CSVs, the publish rules, held medicines, scan links
(2 Dec 2026). The real data files in 5_data_and_sources/tomato are read, so a broken file fails here."""
import pytest

from app.problem_rules import (
    book_key_for_scan, can_publish, for_reader, is_registered, read_problems, worst_hazard,
)
from app.scripts.load_crop_problems import MEDICINES_FILE, PROBLEMS_FILE, load

PROBLEMS = PROBLEMS_FILE.read_text(encoding="utf-8")
MEDICINES = MEDICINES_FILE.read_text(encoding="utf-8")


def by_key(docs):
    return {d["key"]: d for d in docs}


def test_real_files_load_without_errors():
    docs, errors = read_problems(PROBLEMS, MEDICINES)
    assert errors == []
    d = by_key(docs)
    assert sorted(d) == sorted(f"tomato-T{n}" for n in (1, 2, 3, 5, 6, 8, 9, 10))
    assert sum(len(x["medicines"]) for x in docs) == 11
    assert all(x["page"] and x["source"] for x in docs)  # every item says where it came from
    blight = d["tomato-T1"]
    assert blight["name_ne"] == "डढुवा रोग" and blight["page"] == "221-222"
    assert [m["option"] for m in blight["medicines"]] == ["1", "2", "3", "4", "5", "6", "7"]
    first = blight["medicines"][0]
    assert first["dose_as_printed"].startswith("१.५ ग्राम") and first["hazard"] == "II" and first["hazard_level"] == "moderate"
    assert d["tomato-T2"]["medicines"] == []  # the book gives no medicine for mosaic virus: nothing is added


def test_bt_is_held_because_the_strength_differs_from_the_registered_list():
    d = by_key(read_problems(PROBLEMS, MEDICINES)[0])
    meds = {m["name_en"]: m for m in d["tomato-T8"]["medicines"]}
    bt = next(m for name, m in meds.items() if name.startswith("Bacillus"))
    assert bt["held"] is True and "0.5%" in bt["check_note"]
    assert all(not m["held"] for name, m in meds.items() if not name.startswith("Bacillus"))
    shown = for_reader(d["tomato-T8"], admin=False)["medicines"]
    assert len(shown) == 2 and not any(m["name_en"].startswith("Bacillus") for m in shown)
    assert len(for_reader(d["tomato-T8"], admin=True)["medicines"]) == 3


def test_hazard_and_registration_helpers():
    assert worst_hazard("II (copper oxychloride); U (mancozeb)") == "II"
    assert worst_hazard("U") == "U" and worst_hazard("III") == "III" and worst_hazard("") is None
    assert is_registered("yes (1 product, as WDG)") and not is_registered("strength differs") and not is_registered("")


def test_publishing_needs_a_checked_row_but_hiding_is_always_allowed():
    assert can_publish(verified=True, published=True)
    assert not can_publish(verified=False, published=True)
    assert can_publish(verified=False, published=False)


def test_scan_labels_lead_to_the_book_only_where_the_book_has_advice():
    assert book_key_for_scan("tomato", "early_blight") == "tomato-T1"
    assert book_key_for_scan("tomato", "late_blight") == "tomato-T1"
    assert book_key_for_scan("tomato", "tomato_yellow_leaf_curl_virus") == "tomato-T3"
    assert book_key_for_scan("tomato", "leaf_miner") == "tomato-T8"  # tomato-only model, 2 Dec 2026
    assert book_key_for_scan("tomato", "septoria_leaf_spot") is None  # no advice in the book
    assert book_key_for_scan("tomato", "healthy") is None


HEAD_P = PROBLEMS.splitlines()[0]
HEAD_M = MEDICINES.splitlines()[0]


def test_bad_files_load_nothing():
    cols = HEAD_P.split(",")
    row = ",".join({"crop": "tomato", "id": "T1", "kind": "disease", "name_ne": "डढुवा", "printed_page": "221",
                    "source": "src"}.get(c, "") for c in cols)
    assert read_problems("crop,id\ntomato,T1", HEAD_M)[1][0]["error"].startswith("Missing columns")
    _, errors = read_problems(f"{HEAD_P}\n{row.replace('tomato', 'maize', 1)}", HEAD_M)
    assert "Unknown crop" in errors[0]["error"]
    _, errors = read_problems(f"{HEAD_P}\n{row.replace('disease', 'weather', 1)}", HEAD_M)
    assert "kind" in errors[0]["error"]
    _, errors = read_problems(f"{HEAD_P}\n{row}\n{row}", HEAD_M)
    assert "twice" in errors[0]["error"]
    mcols = HEAD_M.split(",")
    med = ",".join({"crop": "tomato", "problem_id": "T7", "option": "1", "medicine_ne": "X", "dose_as_printed": "१ ग्राम",
                    "registered": "yes", "printed_page": "221", "banned_in_nepal": "no"}.get(c, "") for c in mcols)
    docs, errors = read_problems(f"{HEAD_P}\n{row}", f"{HEAD_M}\n{med}")
    assert docs == [] and "No problem T7" in errors[0]["error"]
    banned = med.replace("T7", "T1")[: -len("no")] + "yes"
    docs, errors = read_problems(f"{HEAD_P}\n{row}", f"{HEAD_M}\n{banned}")
    assert docs == [] and "banned" in errors[0]["error"]


# ---------------- the endpoints, with the fake database ----------------
fastapi = pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from app.problem_schemas import LoadBookIn, ProblemPublishIn  # noqa: E402
from app.routers import crop_problems as api  # noqa: E402
from tests.fake_mongo import FakeDb  # noqa: E402

ADMIN = {"_id": ObjectId(), "role": "admin", "full_name": "Admin"}
FARMER = {"_id": ObjectId(), "role": "farmer", "full_name": "Hari"}
BUYER = {"_id": ObjectId(), "role": "buyer", "full_name": "Sita"}


def test_load_check_publish_hide():
    db = FakeDb()
    out = api.load_book(LoadBookIn(), admin=ADMIN, db=db)
    assert (out.added, out.errors) == (8, [])
    assert api.load_book(LoadBookIn(), admin=ADMIN, db=db).unchanged == 8  # loading again changes nothing
    assert api.list_problems(crop="tomato", show_all=False, user=FARMER, db=db).items == []  # drafts are hidden
    assert len(api.list_problems(crop=None, show_all=True, user=ADMIN, db=db).items) == 8
    assert api.list_problems(crop=None, show_all=True, user=FARMER, db=db).items == []  # "all" is for the admin only

    with pytest.raises(HTTPException) as e:
        api.publish_problem("tomato-T8", ProblemPublishIn(published=True), admin=ADMIN, db=db)
    assert e.value.status_code == 422  # not checked yet

    api.publish_problem("tomato-T8", ProblemPublishIn(published=True, verified=True), admin=ADMIN, db=db)
    seen = api.list_problems(crop="tomato", show_all=False, user=BUYER, db=db).items
    assert [p.id for p in seen] == ["tomato-T8"]
    assert len(seen[0].medicines) == 2  # Bt is held back
    assert len(api.get_problem("tomato-T8", user=ADMIN, db=db).medicines) == 3
    assert api.get_problem("tomato-T8", user=FARMER, db=db).name_ne == "गोलभेंडाको पात खन्ने कीरा"

    api.publish_problem("tomato-T8", ProblemPublishIn(published=False), admin=ADMIN, db=db)
    with pytest.raises(HTTPException) as e:
        api.get_problem("tomato-T8", user=FARMER, db=db)
    assert e.value.status_code == 404
    actions = [a["action"] for a in db.admin_activity.docs]
    assert actions == ["problems_loaded", "problems_loaded", "problem_published", "problem_hidden"]


def test_a_changed_row_becomes_a_draft_again_only_with_update():
    db = FakeDb()
    load(db, PROBLEMS, MEDICINES)
    db.crop_problems.update_one({"key": "tomato-T1"}, {"$set": {"verified": True, "published": True}})
    changed = PROBLEMS.replace("Collect and burn sick plants", "Collect and burn diseased plants")
    assert load(db, changed, MEDICINES)["changed_not_replaced"] == 1
    assert db.crop_problems.find_one({"key": "tomato-T1"})["published"] is True
    assert load(db, changed, MEDICINES, update=True)["replaced"] == 1
    t1 = db.crop_problems.find_one({"key": "tomato-T1"})
    assert t1["published"] is False and t1["verified"] is False  # must be checked again
