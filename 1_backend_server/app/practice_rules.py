"""Crop practices (variety, planting time per zone, fertilizer and seed per ropani) read from a CSV made from a
verified book. Standard library only, so the rules are easy to test.

Status: PROPOSED (added 25 Nov 2026). The first data file is 5_data_and_sources/guidance/koshi_krishi_diary_2083_vegetables.csv,
copied from the Koshi Province Agriculture Diary 2083 with page numbers. Nothing here invents a number: every amount
comes from a CSV cell, and an empty cell stays empty.
"""
from __future__ import annotations

import csv
import io
import re

from app.zone_rules import ZONES, parse_months

CROPS = ("tomato", "potato", "cauliflower", "cabbage", "green_beans")
SEED_UNITS = ("g", "kg")
REQUIRED = ("crop", "varieties", "source", "page")
COLUMNS = (
    "crop", "group_ne", "varieties", "timing_high_hills", "timing_mid_hills", "timing_terai", "compost", "urea", "dap", "mop",
    "row_cm", "plant_cm", "seed_text", "seed_min", "seed_max", "seed_unit", "seedlings_per_ropani", "days_to_harvest", "notes",
    "source", "page", "check_note",
)
TIMING_COLUMN = {"terai": "timing_terai", "mid_hills": "timing_mid_hills", "high_hills": "timing_high_hills"}

_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


class RowError(ValueError):
    pass


def parse_range(text: str | None) -> tuple[float, float] | None:
    """'1500-2000' -> (1500, 2000); '8' -> (8, 8); '1500-' -> (1500, 1500); '' or '-' -> None."""
    t = (text or "").translate(_DEV_DIGITS).replace("–", "-").replace("—", "-").replace(",", "").strip()
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", t)]
    if not nums:
        return None
    lo, hi = nums[0], nums[1] if len(nums) > 1 else nums[0]
    if hi < lo:
        lo, hi = hi, lo
    return lo, hi


def _num(value: str, name: str, whole: bool = False) -> float | int | None:
    v = (value or "").strip()
    if not v:
        return None
    try:
        n = float(v.translate(_DEV_DIGITS))
    except ValueError:
        raise RowError(f"{name} must be a number, not '{v}'.")
    if n < 0:
        raise RowError(f"{name} cannot be negative.")
    return int(n) if whole else n


def row_to_practice(row: dict) -> dict:
    """One CSV row -> the document saved in crop_practices. Raises RowError with a short reason."""
    r = {k: (row.get(k) or "").strip() for k in COLUMNS}
    for k in REQUIRED:
        if not r[k]:
            raise RowError(f"'{k}' is required.")
    if r["crop"] not in CROPS:
        raise RowError(f"Unknown crop '{r['crop']}' (use one of {', '.join(CROPS)}).")
    page = _num(r["page"], "page", whole=True)
    unit = r["seed_unit"] or None
    if unit and unit not in SEED_UNITS:
        raise RowError("seed_unit must be g or kg.")
    seed_min, seed_max = _num(r["seed_min"], "seed_min"), _num(r["seed_max"], "seed_max")
    if (seed_min is not None or seed_max is not None) and not unit:
        raise RowError("Give seed_unit (g or kg) for the seed amount.")
    if seed_min is not None and seed_max is not None and seed_max < seed_min:
        raise RowError("seed_max is smaller than seed_min.")
    fert = {}
    for k in ("compost", "urea", "dap", "mop"):
        rng = parse_range(r[k])
        fert[k] = {"text": r[k] or None, "min": rng[0] if rng else None, "max": rng[1] if rng else None}
    timing = {z: r[TIMING_COLUMN[z]] or None for z in ZONES}
    return {
        "crop": r["crop"],
        "group_ne": r["group_ne"] or None,
        "varieties": r["varieties"],
        "timing": timing,
        "months": {z: parse_months(timing[z]) for z in ZONES},
        "per_ropani": fert,
        "row_cm": r["row_cm"] or None,
        "plant_cm": r["plant_cm"] or None,
        "seed": {"text": r["seed_text"] or None, "min": seed_min, "max": seed_max if seed_max is not None else seed_min,
                 "unit": unit, "seedlings": _num(r["seedlings_per_ropani"], "seedlings_per_ropani", whole=True)},
        "days_to_harvest": r["days_to_harvest"] or None,
        "notes": r["notes"] or None,
        "source": r["source"],
        "page": page,
        "check_note": r["check_note"] or None,
    }


def read_csv(text: str) -> tuple[list[dict], list[dict]]:
    """CSV text -> (practices, errors). Each error is {'line': n, 'error': '...'} (line 2 = first data row)."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        return [], [{"line": 1, "error": f"Missing columns: {', '.join(missing)}"}]
    good, errors = [], []
    for i, row in enumerate(reader, start=2):
        if not any((v or "").strip() for v in row.values()):
            continue
        try:
            good.append(row_to_practice(row))
        except RowError as e:
            errors.append({"line": i, "error": str(e)})
    return good, errors


def fits_zone(practice: dict, zone: str) -> bool:
    """A practice is shown for a zone only when the book gives a planting time there."""
    return bool(practice.get("timing", {}).get(zone))


# Land measures in square metres (Nepal's standard conversions).
SQ_M = {"ropani": 508.72, "aana": 31.795, "bigha": 6772.63, "kattha": 338.63, "dhur": 16.93, "hectare": 10000.0, "sqm": 1.0}


def to_ropani(area: float, unit: str) -> float:
    if area is None or area <= 0:
        raise ValueError("Area must be more than zero.")
    if unit not in SQ_M:
        raise ValueError("Unknown land unit.")
    return area * SQ_M[unit] / SQ_M["ropani"]


def amounts_for_area(practice: dict, ropani: float) -> dict:
    """Fertilizer and seed for an area, straight from the per-ropani figures. A missing figure stays None."""
    def scale(rng):
        if not rng or rng.get("min") is None:
            return None
        return {"min": round(rng["min"] * ropani, 2), "max": round(rng["max"] * ropani, 2)}

    fert = {k: scale(v) for k, v in practice["per_ropani"].items()}
    seed = practice.get("seed") or {}
    seed_out = None
    if seed.get("min") is not None and seed.get("unit"):
        seed_out = {"min": round(seed["min"] * ropani, 2), "max": round(seed["max"] * ropani, 2), "unit": seed["unit"]}
    seedlings = round(seed["seedlings"] * ropani) if seed.get("seedlings") else None
    return {"ropani": round(ropani, 2), "fertilizer_kg": fert, "seed": seed_out, "seedlings": seedlings}
