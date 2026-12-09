"""Rules for a user's own "main crops" on the price dashboard. Standard library only, easy to test.

Status: Proposed (asked by the student on 3 Dec 2026), Implemented.
A user can keep any Kalimati item on the price dashboard so they need not search the long All items list every day.
This is only for FOLLOWING PRICES: what a farmer can sell (listings) stays the 5 approved crops.

A "pick" is one card on the dashboard, written as text so it can be saved in a list:
  crop:tomato          one of the 5 approved crops, with all its Kalimati varieties (the default list)
  item:<item_key>      one Kalimati item, e.g. item:प्याजसुकेको(भारतीय) (the item_key is the Nepali name without spaces)
"""
from app.price_summary import CROPS_ORDER

DEFAULT_PICKS: tuple[str, ...] = tuple(f"crop:{c}" for c in CROPS_ORDER)
# At most 5 main crops (the student's decision, 3 Dec 2026): to add another, the user first removes one.
MAX_PICKS = 5
MAX_ITEM_KEY = 120


class PickError(ValueError):
    """A pick list that cannot be saved; the message is shown to the user."""


def parse_pick(pick: str) -> tuple[str, str] | None:
    """('crop', 'tomato') or ('item', '<item_key>'), or None when the text is not a valid pick."""
    kind, sep, value = pick.strip().partition(":")
    if not sep or not value:
        return None
    if kind == "crop" and value in CROPS_ORDER:
        return kind, value
    if kind == "item" and len(value) <= MAX_ITEM_KEY and not any(ch.isspace() for ch in value):
        return kind, value
    return None


def clean_picks(picks: list[str]) -> list[str]:
    """The picks in the user's order, each once. Refuses an unknown pick or a list longer than MAX_PICKS."""
    out: list[str] = []
    for raw in picks:
        parsed = parse_pick(raw)
        if parsed is None:
            raise PickError(f"Not a crop or Kalimati item: {raw[:60]!r}")
        text = f"{parsed[0]}:{parsed[1]}"
        if text not in out:
            out.append(text)
    if len(out) > MAX_PICKS:
        raise PickError(f"At most {MAX_PICKS} main crops can be kept. Remove one before adding another.")
    return out


def picks_for_user(user: dict | None) -> list[str]:
    """The user's saved list; the 5 approved crops when nothing was saved yet (an empty saved list stays empty)."""
    saved = (user or {}).get("price_picks")
    return list(DEFAULT_PICKS) if saved is None else list(saved)[:MAX_PICKS]  # a list saved before the limit: first 5

