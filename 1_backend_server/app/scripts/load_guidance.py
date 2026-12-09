"""Load crop practices from a CSV made from a verified book, as UNPUBLISHED drafts. Farmers see nothing until an
admin has checked each row against the book (page number in every row) and published it (Admin > More > Crop guidance).

  .venv/bin/python -m app.scripts.load_guidance                      the Koshi diary file, new rows only
  .venv/bin/python -m app.scripts.load_guidance path/to/file.csv     another file
  .venv/bin/python -m app.scripts.load_guidance --update             also replace changed rows (they become drafts again)

Status: PROPOSED (25 Nov 2026). The same import is in the admin screens (upload a CSV).
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.database import get_db
from app.extras_indexes import ensure_extras_indexes
from app.practice_rules import read_csv

DEFAULT = Path(__file__).resolve().parents[3] / "5_data_and_sources" / "guidance" / "koshi_krishi_diary_2083_vegetables.csv"


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = Path(args[0]) if args else DEFAULT
    good, errors = read_csv(path.read_text(encoding="utf-8"))
    if errors:
        for e in errors:
            print(f"line {e['line']}: {e['error']}")
        print("Nothing was loaded. Fix the lines above first.")
        return 1
    db = get_db()
    ensure_extras_indexes(db)
    added = replaced = kept = 0
    stamp = datetime.now(timezone.utc)
    for p in good:
        key = {"crop": p["crop"], "varieties": p["varieties"]}
        existing = db.crop_practices.find_one(key, {"_id": 1})
        if existing and "--update" not in sys.argv:
            kept += 1
            continue
        db.crop_practices.update_one(
            key, {"$set": {**p, "verified": False, "published": False, "updated_at": stamp}, "$setOnInsert": {"created_at": stamp}},
            upsert=True)
        if existing:
            replaced += 1
        else:
            added += 1
    print(f"Loaded from {path.name}: {added} new drafts, {replaced} replaced, {kept} already there (unchanged).")
    print("Farmers see none of them until an admin checks each row against the book and publishes it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
