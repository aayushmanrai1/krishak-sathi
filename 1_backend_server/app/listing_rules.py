"""Business rules for harvest listings. Standard library only, so they are easy to test."""
import json
import math
import re
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

# The five crops in the approved synopsis.
CROPS = ("tomato", "potato", "cauliflower", "cabbage", "green_beans")
# Units shown in the prototype. OPEN DECISION: how many kg is a 'crate'? Price is per chosen unit.
UNITS = ("kg", "crate", "quintal")

# Which status changes are allowed. 'closed' is final (a closed listing cannot reopen).
ALLOWED_TRANSITIONS = {
    "draft": {"active", "closed"},
    "active": {"paused", "closed"},
    "paused": {"active", "closed"},
    "closed": set(),
}

# Pilot area: Krishak Sathi works only in Ilam and Jhapa (the student's decision, 25 Nov 2026; before that, all Nepal).
PILOT_DISTRICTS = ("Ilam", "Jhapa")
_DISTRICT_NAMES = {"ilam": "Ilam", "इलाम": "Ilam", "jhapa": "Jhapa", "झापा": "Jhapa"}
# Box around the two districts (south, west, north, east): a quick first check. The real test is the district
# outlines in 5_data_and_sources/geo/ilam_jhapa_districts.geojson (OpenStreetMap, ODbL), because a box also takes in strips of
# India and of the neighbouring districts. The Flutter app uses the same outlines (pilot_area.g.dart).
PILOT_BOX = (26.33, 87.57, 27.14, 88.22)
AREA_FILE = Path(__file__).resolve().parents[2] / "5_data_and_sources" / "geo" / "ilam_jhapa_districts.geojson"
# The outlines are simplified to about 200 m, so a pin this close outside the line still counts (river banks).
EDGE_KM = 0.5

def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, set())


def remaining(quantity_c: int, reserved_c: int, sold_c: int = 0) -> int:
    """Quantity (in hundredths) still open to order. Never negative."""
    return max(0, quantity_c - reserved_c - sold_c)


def approximate(lat: float, lng: float) -> tuple[float, float]:
    """Round to 2 decimals (about 1 km) so exact farm locations are not exposed."""
    return round(lat, 2), round(lng, 2)


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    return value or None


def validate_ready_date(value: str, today: date | None = None) -> str:
    """Date the produce is ready, as YYYY-MM-DD (AD). Today or later (1 day grace), within a year."""
    today = today or date.today()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise ValueError("Use the date format YYYY-MM-DD.")
    try:
        d = date.fromisoformat(value)
    except ValueError:
        raise ValueError("That date does not exist.")
    if d < today - timedelta(days=1):
        raise ValueError("The ready date cannot be in the past.")
    if d > today + timedelta(days=365):
        raise ValueError("The ready date is too far ahead (more than a year).")
    return value


@lru_cache(maxsize=1)
def pilot_outlines() -> tuple[tuple[str, tuple[tuple[float, float], ...]], ...]:
    """(district, ((lat, lng), ...)) for Ilam and Jhapa. Empty if the file is missing (then only the box is used)."""
    if not AREA_FILE.is_file():
        return ()
    data = json.loads(AREA_FILE.read_text(encoding="utf-8"))
    out = []
    for feature in data["features"]:
        for ring in feature["geometry"]["coordinates"][:1]:  # outer ring
            out.append((feature["properties"]["district"], tuple((lat, lng) for lng, lat in ring)))
    return tuple(out)


def _inside(lat: float, lng: float, ring) -> bool:
    """Ray casting: is the point inside the closed line?"""
    inside = False
    for (y1, x1), (y2, x2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lng < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def _km_to_line(lat: float, lng: float, ring) -> float:
    """Shortest distance from the point to the outline, in km (flat-earth, fine for a few km)."""
    kx, ky = 111.32 * math.cos(math.radians(lat)), 110.57
    best = float("inf")
    for (y1, x1), (y2, x2) in zip(ring, ring[1:] + ring[:1]):
        ax, ay, bx, by = (x1 - lng) * kx, (y1 - lat) * ky, (x2 - lng) * kx, (y2 - lat) * ky
        dx, dy = bx - ax, by - ay
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


def district_at(lat: float, lng: float) -> str | None:
    """'Ilam', 'Jhapa', or None when the point is outside both districts (allowing EDGE_KM at the border)."""
    south, west, north, east = PILOT_BOX
    if not (south <= lat <= north and west <= lng <= east):
        return None
    outlines = pilot_outlines()
    if not outlines:
        return "Ilam" if lat >= 26.75 else "Jhapa"  # no outline file: the box alone, rough split
    for district, ring in outlines:
        if _inside(lat, lng, ring):
            return district
    for district, ring in outlines:
        if _km_to_line(lat, lng, ring) <= EDGE_KM:
            return district
    return None


def in_pilot_area(lat: float, lng: float) -> bool:
    return district_at(lat, lng) is not None


def validate_coordinates(lat: float | None, lng: float | None) -> None:
    if (lat is None) != (lng is None):
        raise ValueError("Give both latitude and longitude, or neither.")
    if lat is None:
        return
    if not in_pilot_area(lat, lng):
        raise ValueError("The place is outside Ilam and Jhapa. Krishak Sathi works only in these two districts for now.")


def pilot_district(value: str | None) -> str | None:
    """'ilam', ' Ilam District', 'इलाम' -> 'Ilam'. Any other district is refused (pilot area only)."""
    if value is None:
        return None
    key = " ".join(value.split()).lower()
    key = key.removesuffix(" district").removesuffix(" जिल्ला")
    if key in _DISTRICT_NAMES:
        return _DISTRICT_NAMES[key]
    raise ValueError("Krishak Sathi works only in Ilam and Jhapa for now. Choose Ilam or Jhapa.")
