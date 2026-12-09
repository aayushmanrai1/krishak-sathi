"""Rules for farm-input order REQUESTS (seed, compost, fertilizer ... from a shop in the input-shop directory).

Status: PROPOSED (added 25 Nov 2026; "ordering from input shops" was on the not-built list).
Input shops have no accounts in the app, so a request goes to the admin, who passes it on to the shop by phone
and keeps the status up to date. No prices or money: price and payment are agreed with the shop directly.

  requested     farmer sent it
  forwarded     admin passed it on to the shop
  ready         the shop has it ready to collect
  collected     the farmer picked it up (end)
  not_available the shop cannot supply it (end)
  cancelled     withdrawn (end)
Standard library only, so it is easy to test.
"""

INPUT_ORDER_STATUSES = ("requested", "forwarded", "ready", "collected", "not_available", "cancelled")

# What the ADMIN may change a request to, from each status.
ADMIN_TRANSITIONS = {
    "requested": {"forwarded", "not_available", "cancelled"},
    "forwarded": {"ready", "not_available", "cancelled"},
    "ready": {"collected", "cancelled"},
    "collected": set(),
    "not_available": set(),
    "cancelled": set(),
}

# The farmer may withdraw a request until the shop has it ready.
FARMER_CAN_CANCEL = {"requested", "forwarded"}

INPUT_UNITS = ("kg", "g", "packet", "bag", "litre", "piece", "bottle")
MAX_ITEMS = 10


def admin_can_set(current: str, new: str) -> bool:
    return new in ADMIN_TRANSITIONS.get(current, set())


def farmer_can_cancel(current: str) -> bool:
    return current in FARMER_CAN_CANCEL


def needs_reason(new: str) -> bool:
    """Saying no to a farmer always needs a short reason they can read."""
    return new in {"not_available", "cancelled"}


def is_open(status: str) -> bool:
    return status in {"requested", "forwarded", "ready"}
