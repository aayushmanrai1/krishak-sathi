"""Builds the "Updates" list from what already exists in the database (no extra collection to keep in step).

An update is something the OTHER side (or the admin / system) did on one of my orders or payments.
"""
from datetime import datetime, timedelta, timezone

from app.call_rules import is_missed_for_callee

MAX_AGE_DAYS = 30
MAX_ITEMS = 40


def _aware(value):
    if isinstance(value, datetime) and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def build_feed(user: dict, role: str, orders: list[dict], payments: list[dict], now: datetime,
               input_orders: list[dict] | None = None, offers: list[dict] | None = None,
               my_complaints: list[dict] | None = None, about_me: list[dict] | None = None,
               messages: list[dict] | None = None, calls: list[dict] | None = None) -> list[dict]:
    """role is 'farmer' or 'buyer'. Returns newest first. [input_orders]: the farmer's input requests
    (added 25 Nov 2026); each change the admin made shows as kind 'input_<status>'.
    Added 3 Dec 2026 (Proposed): [offers] (price offers: the other side's offers and counters, and when they ended
    it or nobody answered in time), [my_complaints] (my reports the admin has handled; never the admin's reason) and
    [about_me] (complaints about me the admin acted on: a warning or a paused listing, with the admin's reason; never
    who reported).
    Added 3 Dec 2026 (Proposed): [messages] on my orders; only the newest message from the other side per order shows,
    so a long talk does not fill the list (kind 'message': 'quick' is a ready-made message's key, 'note' a typed one).
    Added 4 Dec 2026 (Proposed): [calls] in the app that rang for me and I did not pick up (kind 'call_missed')."""
    oldest = now - timedelta(days=MAX_AGE_DAYS)
    by_id = {o["_id"]: o for o in orders}
    items: list[dict] = []

    def other(order: dict) -> str:
        return order["buyer_name"] if role == "farmer" else order["farmer_name"]

    for o in orders:
        for h in o.get("status_history", []):
            at = _aware(h["at"])
            if h.get("by_role") == role or at < oldest:
                continue
            items.append({"kind": h["status"].replace(" ", "_"), "at": at, "order_id": str(o["_id"]), "order_code": o["code"],
                          "crop": o["crop"], "other_name": other(o), "by_role": h.get("by_role"), "note": h.get("note"), "amount": None})
    for p in payments:
        o = by_id.get(p["order_id"])
        if o is None:
            continue
        created = _aware(p["created_at"])
        if p.get("recorded_by_role") != role and created >= oldest:
            items.append({"kind": "payment_recorded", "at": created, "order_id": str(o["_id"]), "order_code": o["code"],
                          "crop": o["crop"], "other_name": other(o), "by_role": p.get("recorded_by_role"), "note": None,
                          "amount": round(p["amount_paisa"] / 100, 2)})
        resolved = _aware(p.get("resolved_at"))
        if resolved and resolved >= oldest and p.get("resolved_by") != user["_id"] and p["status"] in ("confirmed", "rejected", "voided") \
                and not (p["status"] == "confirmed" and resolved == created):
            items.append({"kind": f"payment_{p['status']}", "at": resolved, "order_id": str(o["_id"]), "order_code": o["code"],
                          "crop": o["crop"], "other_name": other(o), "by_role": None, "note": p.get("reason"),
                          "amount": round(p["amount_paisa"] / 100, 2)})
    for r in input_orders or []:
        for h in r.get("history", []):
            at = _aware(h["at"])
            if h.get("by") != "admin" or at < oldest:
                continue
            items.append({"kind": f"input_{h['status']}", "at": at, "order_id": str(r["_id"]), "order_code": r["code"],
                          "crop": "", "other_name": r["shop_name"], "by_role": "admin", "note": h.get("note"), "amount": None})
    for f in offers or []:
        other_name = f["buyer_name"] if role == "farmer" else f["farmer_name"]
        base = {"order_id": str(f["_id"]), "order_code": f["code"], "crop": f["crop"], "other_name": other_name,
                "unit": f.get("unit")}
        for i, m in enumerate(f.get("moves", [])):
            at = _aware(m["at"])
            if m["by"] == role or at < oldest:
                continue
            items.append({**base, "kind": "offer_new" if i == 0 else "offer_counter", "at": at, "by_role": m["by"],
                          "note": m.get("note"), "amount": round(m["price_paisa"] / 100, 2)})
        ended = _aware(f.get("ended_at"))
        # 'agreed' is not repeated here: the new order's "price agreed" step already shows in the list.
        if ended and ended >= oldest and f["status"] in ("declined", "withdrawn", "expired", "ended") and f.get("ended_by") != role:
            items.append({**base, "kind": f"offer_{f['status']}", "at": ended, "by_role": f.get("ended_by"),
                          "note": f.get("end_note"), "amount": None})
    for c in my_complaints or []:
        resolved = _aware(c.get("resolved_at"))
        if resolved and resolved >= oldest and c["status"] != "open":
            items.append({"kind": "complaint_closed" if c["status"] == "dismissed" else "complaint_actioned", "at": resolved,
                          "order_id": str(c["_id"]), "order_code": c["code"], "crop": "", "other_name": c["target_name"],
                          "by_role": "admin", "note": None, "amount": None})
    for c in about_me or []:
        resolved = _aware(c.get("resolved_at"))
        if resolved and resolved >= oldest and c["status"] in ("warned", "listing_paused"):
            items.append({"kind": "warning" if c["status"] == "warned" else "listing_paused_admin", "at": resolved,
                          "order_id": str(c["_id"]), "order_code": c["code"], "crop": "", "other_name": "Krishak Sathi",
                          "by_role": "admin", "note": c.get("admin_reason"), "amount": None})
    newest: dict = {}
    for m in messages or []:
        at = _aware(m["created_at"])
        o = by_id.get(m["order_id"])
        if o is None or m.get("by_role") == role or at < oldest:
            continue
        if m["order_id"] not in newest or at > newest[m["order_id"]]["at"]:
            newest[m["order_id"]] = {"kind": "message", "at": at, "order_id": str(o["_id"]), "order_code": o["code"],
                                     "crop": o["crop"], "other_name": other(o), "by_role": m.get("by_role"),
                                     "note": m.get("text"), "amount": None, "quick": m.get("quick")}
    items.extend(newest.values())
    # Calls inside the app that I did not pick up (Proposed, 3-4 Dec 2026): there is no push, so Updates shows them.
    for c in calls or []:
        at = _aware(c["created_at"])
        if at < oldest or c.get("callee_id") != user["_id"] or not is_missed_for_callee(c, now):
            continue
        items.append({"kind": "call_missed", "at": at, "order_id": str(c["order_id"]), "order_code": c["order_code"],
                      "crop": c["crop"], "other_name": c["caller_name"], "by_role": c.get("caller_role"), "note": None,
                      "amount": None})
    items.sort(key=lambda i: i["at"], reverse=True)
    return items[:MAX_ITEMS]


def count_unread(items: list[dict], seen_at) -> int:
    seen = _aware(seen_at)
    return sum(1 for i in items if seen is None or i["at"] > seen)
