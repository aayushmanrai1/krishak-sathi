"""Crop diseases and pests from a verified book (symptoms, cause as printed, care, medicines with doses as printed).
Standard library only, so the rules are easy to test.

Status: PROPOSED (added 2 Dec 2026, supervisor list item 15: "tomato first"). The data files are
5_data_and_sources/tomato/tomato_problems_koshi_diary_2083.csv and tomato_medicines_koshi_diary_2083.csv, copied by hand
from the Koshi Province Agriculture Diary 2083 (printed pages 221-224 and 251-252), with every medicine checked against
Nepal's registered and banned pesticide lists (PQPMC, 2081).

Rules:
- Nothing is invented: every text and dose comes from a CSV cell; an empty cell stays empty.
- Rows load as drafts. Farmers and buyers see a problem only after an admin has CHECKED it against the book and then
  PUBLISHED it; publishing an unchecked row is refused.
- A medicine whose registration is not a plain "yes" (for example Bt, where the book's 1% WP differs from the
  registered 0.5% WP) is HELD: only the admin sees it, until the CSV is corrected and loaded again.
- The hazard class (WHO class from the registered list) is shown with every medicine.
"""
from __future__ import annotations

import csv
import io
import re

CROPS = ("tomato", "potato", "cauliflower", "cabbage", "green_beans")
KINDS = ("disease", "pest")

PROBLEM_COLUMNS = (
    "crop", "id", "kind", "name_ne", "name_en", "symptoms_ne", "symptoms_en", "cause_en", "damage_en", "care_ne", "care_en",
    "biological_ne", "printed_page", "pdf_page", "check_note", "source", "book_table",
)
PROBLEM_REQUIRED = ("crop", "id", "kind", "name_ne", "printed_page", "source")
MEDICINE_COLUMNS = (
    "crop", "problem_id", "option", "medicine_ne", "medicine_en", "dose_as_printed", "amount", "unit", "per_litres",
    "when_as_printed", "registered", "list_pages", "who_class", "printed_page", "check_note", "source", "banned_in_nepal",
)
MEDICINE_REQUIRED = ("crop", "problem_id", "option", "medicine_ne", "dose_as_printed", "registered", "printed_page")

# WHO hazard classes as printed in the registered list, most dangerous first.
HAZARD_ORDER = ("Ia", "Ib", "II", "III", "U")
HAZARD_LEVEL = {"Ia": "extreme", "Ib": "high", "II": "moderate", "III": "slight", "U": "unlikely"}

# Leaf-scan labels that have advice in the book. The book has ONE blight row (डढुवा रोग), so early and late blight both
# lead to it. Labels not listed here (Septoria, leaf mould, bacterial spot, target spot, spider mites) have no book advice.
SCAN_TO_BOOK = {
    "tomato__early_blight": "T1",
    "tomato__late_blight": "T1",
    "tomato__tomato_mosaic_virus": "T2",
    "tomato__tomato_yellow_leaf_curl_virus": "T3",
    "tomato__leaf_miner": "T8",   # Tuta absoluta; the tomato-only model has this label since 3 Dec 2026
}


class RowError(ValueError):
    pass


def problem_key(crop: str, ref: str) -> str:
    """The id used in links: 'tomato-T1'. Stays the same when the rows are loaded again."""
    return f"{crop}-{ref}"


def book_key_for_scan(crop: str, condition: str) -> str | None:
    """'tomato', 'early_blight' -> 'tomato-T1' when the book has advice for that scan label, else None."""
    ref = SCAN_TO_BOOK.get(f"{crop}__{condition}")
    return problem_key(crop, ref) if ref else None


def worst_hazard(text: str | None) -> str | None:
    """'II (copper oxychloride); U (mancozeb)' -> 'II'. For a mixture the most dangerous part counts. '' -> None."""
    found = re.findall(r"\b(Ia|Ib|III|II|U)\b", text or "")
    if not found:
        return None
    return min(found, key=HAZARD_ORDER.index)


def is_registered(text: str | None) -> bool:
    """Only a plain yes counts ('yes', 'yes (both)', 'yes (1 product, as WDG)'). 'strength differs' or '' is held."""
    return (text or "").strip().lower().startswith("yes")


def _rows(text: str, columns: tuple[str, ...]) -> tuple[list[tuple[int, dict]], list[dict]]:
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    missing = [c for c in columns if c not in (reader.fieldnames or [])]
    if missing:
        return [], [{"line": 1, "error": f"Missing columns: {', '.join(missing)}"}]
    out = []
    for i, row in enumerate(reader, start=2):
        clean = {k: (row.get(k) or "").strip() for k in columns}
        if any(clean.values()):
            out.append((i, clean))
    return out, []


def _need(row: dict, names: tuple[str, ...]) -> None:
    empty = [n for n in names if not row[n]]
    if empty:
        raise RowError(f"Empty: {', '.join(empty)}")


def _blank(value: str) -> str | None:
    return value or None


def read_problems(problems_text: str, medicines_text: str) -> tuple[list[dict], list[dict]]:
    """Both CSVs -> one document per problem with its medicines inside. All or nothing: any error -> no documents."""
    errors: list[dict] = []
    p_rows, e1 = _rows(problems_text, PROBLEM_COLUMNS)
    m_rows, e2 = _rows(medicines_text, MEDICINE_COLUMNS)
    errors += [{**e, "file": "problems"} for e in e1] + [{**e, "file": "medicines"} for e in e2]
    docs: dict[str, dict] = {}
    for line, r in p_rows:
        try:
            _need(r, PROBLEM_REQUIRED)
            if r["crop"] not in CROPS:
                raise RowError(f"Unknown crop '{r['crop']}'.")
            if r["kind"] not in KINDS:
                raise RowError(f"kind must be disease or pest, not '{r['kind']}'.")
            key = problem_key(r["crop"], r["id"])
            if key in docs:
                raise RowError(f"Problem {r['id']} appears twice.")
        except RowError as e:
            errors.append({"file": "problems", "line": line, "error": str(e)})
            continue
        docs[key] = {
            "key": key, "crop": r["crop"], "ref": r["id"], "kind": r["kind"],
            **{f: _blank(r[f]) for f in ("name_ne", "name_en", "symptoms_ne", "symptoms_en", "cause_en", "damage_en", "care_ne",
                                         "care_en", "biological_ne", "pdf_page", "check_note", "book_table")},
            "page": r["printed_page"], "source": r["source"], "medicines": [],
        }
    for line, r in m_rows:
        try:
            _need(r, MEDICINE_REQUIRED)
            key = problem_key(r["crop"], r["problem_id"])
            if key not in docs:
                raise RowError(f"No problem {r['problem_id']} for {r['crop']} in the problems file.")
            if r["banned_in_nepal"].lower() not in ("", "no"):
                raise RowError("A medicine marked as banned in Nepal cannot be loaded.")
        except RowError as e:
            errors.append({"file": "medicines", "line": line, "error": str(e)})
            continue
        hazard = worst_hazard(r["who_class"])
        docs[key]["medicines"].append({
            "option": r["option"], "name_ne": r["medicine_ne"], "name_en": _blank(r["medicine_en"]),
            "dose_as_printed": r["dose_as_printed"], "amount": _blank(r["amount"]), "unit": _blank(r["unit"]),
            "per_litres": _blank(r["per_litres"]), "when_as_printed": _blank(r["when_as_printed"]),
            "registered": r["registered"], "list_pages": _blank(r["list_pages"]), "who_class": _blank(r["who_class"]),
            "hazard": hazard, "hazard_level": HAZARD_LEVEL.get(hazard) if hazard else None,
            "held": not is_registered(r["registered"]), "page": r["printed_page"], "check_note": _blank(r["check_note"]),
        })
    if errors:
        return [], errors
    for d in docs.values():
        d["medicines"].sort(key=lambda m: (int(m["option"]) if m["option"].isdigit() else 99, m["option"]))
    return list(docs.values()), []


def can_publish(verified: bool, published: bool) -> bool:
    """Publishing needs a checked row. Hiding is always allowed."""
    return verified or not published


def for_reader(doc: dict, admin: bool) -> dict:
    """What a farmer or buyer may see: held medicines removed. The admin sees everything."""
    if admin:
        return doc
    return {**doc, "medicines": [m for m in doc.get("medicines", []) if not m.get("held")]}


def same_content(old: dict, new: dict) -> bool:
    """True when a loaded row did not change (so its Checked / Published state can stay)."""
    keys = [k for k in new if k not in ("verified", "published")]
    return all(old.get(k) == new[k] for k in keys)
