"""Who may rate whom, and when. Standard library only.

Farmer rates buyer: Baseline (approved): after the order is delivered, so a farmer can also rate a buyer who has not
paid yet.
Buyer rates farmer: Proposed (3 Dec 2026, the student's request; needs supervisor approval): only after the buyer
confirmed that the vegetables arrived (or an admin settled the delivery), so the rating is about real goods.
Each side rates an order only once (unique database index on order + rater).
"""


def side_in_order(order: dict, user_id) -> str | None:
    if order.get("farmer_id") == user_id:
        return "farmer"
    if order.get("buyer_id") == user_id:
        return "buyer"
    return None


def rating_block_reason(order: dict, side: str) -> str | None:
    """None when [side] may rate this order now; otherwise a sentence saying why not."""
    status = order.get("status")
    if side == "farmer":
        if status in ("delivered", "completed"):
            return None
        return "You can rate the buyer after the order is delivered."
    if side == "buyer":
        delivery = order.get("delivery") or {}
        if status == "completed" or (status == "delivered" and delivery.get("confirmed_at") is not None):
            return None
        return "You can rate the farmer after you confirm that you received the vegetables."
    return "Only the farmer or the buyer of this order can rate it."
