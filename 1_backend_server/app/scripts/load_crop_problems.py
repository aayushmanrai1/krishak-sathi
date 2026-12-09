"""Load crop diseases and pests from the book CSVs as UNPUBLISHED drafts. Farmers and buyers see nothing until an admin
has checked each problem against the book page shown on it and published it (Admin > More > Crop guidance > Diseases).

  .venv/bin/python -m app.scripts.load_crop_problems              the tomato files, new rows only
  .venv/bin/python -m app.scripts.load_crop_problems --update     also replace changed rows (they become drafts again)

The same load is the admin's "Load the book rows" button (POST /api/admin/problems/load-book).
Status: PROPOSED (2 Dec 2026).
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.problem_rules import read_problems, same_content

DATA = Path(__file__).resolve().parents[3] / "5_data_and_sources" / "tomato"
PROBLEMS_FILE = DATA / "tomato_problems_koshi_diary_2083.csv"
MEDICINES_FILE = DATA / "tomato_medicines_koshi_diary_2083.csv"


def load(db, problems_text: str, medicines_text: str, update: bool = False, by=None) -> dict:
    """Saves the rows as drafts. Unchanged rows keep their Checked / Published state. Returns counts and errors."""
    docs, errors = read_problems(problems_text, medicines_text)
    counts = {"added": 0, "replaced": 0, "unchanged": 0, "changed_not_replaced": 0, "errors": errors}
    if errors:
        return counts
    stamp = datetime.now(timezone.utc)
    for d in docs:
        old = db.crop_problems.find_one({"key": d["key"]})
        if old is None:
            db.crop_problems.insert_one({**d, "verified": False, "published": False, "created_at": stamp, "updated_at": stamp,
                                         "updated_by": by})
            counts["added"] += 1
        elif same_content(old, d):
            counts["unchanged"] += 1
        elif update:
            db.crop_problems.update_one({"key": d["key"]}, {"$set": {**d, "verified": False, "published": False,
                                                                     "updated_at": stamp, "updated_by": by}})
            counts["replaced"] += 1
        else:
            counts["changed_not_replaced"] += 1
    return counts


def load_files(db, update: bool = False, by=None) -> dict:
    return load(db, PROBLEMS_FILE.read_text(encoding="utf-8"), MEDICINES_FILE.read_text(encoding="utf-8"), update, by)


def main() -> int:
    from app.database import get_db

    db = get_db()
    out = load_files(db, update="--update" in sys.argv)
    for e in out["errors"]:
        print(f"{e.get('file')} line {e['line']}: {e['error']}")
    if out["errors"]:
        print("Nothing was loaded. Fix the lines above first.")
        return 1
    print(f"Loaded {PROBLEMS_FILE.name}: {out['added']} new drafts, {out['replaced']} replaced, {out['unchanged']} unchanged, "
          f"{out['changed_not_replaced']} changed in the file but kept (use --update to replace them).")
    print("Farmers and buyers see none of them until an admin checks each one against the book and publishes it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
