"""Bargaining (price offers) on a listing. Standard library only, so it is easy to test.

Status: Proposed (3 Dec 2026, the student's request; needs supervisor approval). Implemented.

How it works, in plain words:
  1. A buyer looks at a listing and offers a lower price per unit for a quantity ("move" 1).
  2. The farmer accepts, makes a counter-offer (a new price between the two), or declines.
  3. The buyer accepts the counter, counters again, or withdraws. And so on.
  4. Each side may make at most MAX_OFFERS_EACH price moves. An offer that gets no answer within ANSWER_HOURS ends by
     itself ("expired").
  5. When one side accepts the price the other side offered, an order is made at that agreed price. The order is
     already "accepted", because both sides agreed on the price and the quantity.
Nobody goes backwards: a buyer cannot lower their own last offer, a farmer cannot raise their own last price.
Offers do not hold stock: other buyers can still order while two people bargain.
No money moves: like the rest of Krishak Sathi, this only agrees a price.
"""
from datetime import datetime, timedelta

MAX_OFFERS_EACH = 3        # price moves per side
ANSWER_HOURS = 48          # an offer with no answer for this long ends by itself
MIN_PERCENT_OF_LISTED = 50  # a first offer below half the listed price is refused (protects farmers from silly offers)
NOTE_MAX = 100             # short note with an offer ("I can collect today")

SIDES = ("buyer", "farmer")
OFFER_STATUSES = ("open", "agreed", "declined", "withdrawn", "expired", "ended")
# Which status changes are allowed. Only an open offer can change; every other status is final.
OFFER_TRANSITIONS = {
    "open": {"agreed", "declined", "withdrawn", "expired", "ended"},
    "agreed": set(),
    "declined": set(),   # the farmer ended it
    "withdrawn": set(),  # the buyer ended it
    "expired": set(),    # nobody answered within ANSWER_HOURS
    "ended": set(),      # the listing was closed
}
# Who ends an open offer with which status.
END_STATUS = {"farmer": "declined", "buyer": "withdrawn"}


class OfferError(ValueError):
    """A sentence a farmer or shop owner can understand."""


def rs(paisa: int) -> str:
    """6050 -> 'Rs 60.50', 6000 -> 'Rs 60' (for messages)."""
    return f"Rs {paisa // 100}" if paisa % 100 == 0 else f"Rs {paisa / 100:.2f}"


def can_transition(current: str, new: str) -> bool:
    return new in OFFER_TRANSITIONS.get(current, set())


def other_side(side: str) -> str:
    return "farmer" if side == "buyer" else "buyer"


def last_price(moves: list[dict], side: str) -> int | None:
    """The newest price (paisa) offered by [side], or None if that side has not offered yet."""
    for move in reversed(moves):
        if move["by"] == side:
            return move["price_paisa"]
    return None


def price_on_table(moves: list[dict]) -> int:
    """The price that accepting would agree: the newest move."""
    return moves[-1]["price_paisa"]


def whose_turn(moves: list[dict]) -> str:
    """The side that must answer: the one that did NOT make the newest move. The buyer always makes move 1."""
    return other_side(moves[-1]["by"]) if moves else "buyer"


def moves_left(moves: list[dict], side: str) -> int:
    return max(0, MAX_OFFERS_EACH - sum(1 for m in moves if m["by"] == side))


def min_first_offer(listed_paisa: int) -> int:
    """Lowest first offer allowed, in paisa (half the listed price, rounded up)."""
    return -(-listed_paisa * MIN_PERCENT_OF_LISTED // 100)


def check_first_offer(price_paisa: int, listed_paisa: int) -> None:
    if price_paisa >= listed_paisa:
        raise OfferError(f"Your offer is not below the listed price ({rs(listed_paisa)}). Order at the listed price instead.")
    lowest = min_first_offer(listed_paisa)
    if price_paisa < lowest:
        raise OfferError(f"An offer must be at least half the listed price ({rs(lowest)}).")


def check_counter(moves: list[dict], side: str, price_paisa: int, listed_paisa: int) -> None:
    """A counter-offer must come from the side whose turn it is, and lie strictly between the two last prices."""
    if not moves:
        raise OfferError("There is no offer to answer.")
    if whose_turn(moves) != side:
        raise OfferError("Wait for the other side to answer your offer.")
    if moves_left(moves, side) <= 0:
        raise OfferError("You have used all your offers. Accept the price or end the bargain.")
    buyer_last = last_price(moves, "buyer")
    farmer_last = last_price(moves, "farmer") or listed_paisa
    if side == "buyer":
        if price_paisa <= buyer_last:
            raise OfferError(f"Your new offer must be higher than your last offer ({rs(buyer_last)}).")
        if price_paisa >= farmer_last:
            raise OfferError(f"That is not below the farmer's price ({rs(farmer_last)}). Accept the farmer's price instead.")
    else:
        if price_paisa >= farmer_last:
            raise OfferError(f"Your new price must be lower than your last price ({rs(farmer_last)}).")
        if price_paisa <= buyer_last:
            raise OfferError(f"That is not above the buyer's offer ({rs(buyer_last)}). Accept the buyer's offer instead.")


def can_answer(status: str, moves: list[dict], side: str) -> bool:
    """Accept or counter: only on an open offer, and only by the side whose turn it is."""
    return status == "open" and bool(moves) and whose_turn(moves) == side


def can_end(status: str, side: str) -> bool:
    """Either side can end an open bargain at any time (farmer: decline, buyer: withdraw)."""
    return status == "open" and side in END_STATUS


def expires_at(last_move_at: datetime) -> datetime:
    return last_move_at + timedelta(hours=ANSWER_HOURS)


def is_expired(status: str, expires: datetime | None, now: datetime) -> bool:
    return status == "open" and expires is not None and expires <= now
