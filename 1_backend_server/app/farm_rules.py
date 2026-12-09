"""Several farms per farmer (added 26 Nov 2026 on the student's request; Proposed).

A farmer keeps a list of farms in users.farms (each with an "id" and a "name"). One of them is the main farm
(users.main_farm_id): the Guide's advice, crop reports and the map start from it. A copy of the main farm is also kept
in users.farm, so everything written for a single farm keeps working. Plain Python, no FastAPI, easy to test.
"""
from bson import ObjectId

MAX_FARMS = 10


def farms_of(user: dict) -> list[dict]:
    """The farmer's farms. A farm saved before 26 Nov 2026 (only users.farm) becomes the first farm, "My farm"."""
    farms = [dict(f) for f in user.get("farms") or []]
    if not farms and user.get("farm"):
        farms = [{**user["farm"], "id": str(ObjectId()), "name": "My farm"}]
    return farms


def main_id(user: dict, farms: list[dict]) -> str | None:
    """The main farm's id: the one the farmer chose, else the first farm, else None."""
    ids = [f["id"] for f in farms]
    chosen = user.get("main_farm_id")
    if chosen in ids:
        return chosen
    return ids[0] if ids else None


def stored(farms: list[dict], main: str | None) -> dict:
    """What to save on the user: the list, the main id and the copy of the main farm (or no copy)."""
    copy = next((f for f in farms if f["id"] == main), None)
    return {"farms": farms, "main_farm_id": main, "farm": {k: v for k, v in copy.items() if k != "id"} if copy else None}


def default_name(farms: list[dict]) -> str:
    """'My farm', then 'Farm 2', 'Farm 3', ... for a farm saved without a name."""
    if not farms:
        return "My farm"
    taken = {f.get("name") for f in farms}
    n = len(farms) + 1
    while f"Farm {n}" in taken:
        n += 1
    return f"Farm {n}"
