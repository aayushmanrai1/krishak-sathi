"""End-to-end check of listings -> orders -> payments -> delivery -> ratings against a RUNNING server.

Run (server must be running in another terminal tab):   python -m app.scripts.smoke_test
Optional:  python -m app.scripts.smoke_test http://127.0.0.1:8000

It creates its own temporary users (random phone numbers) in your database, runs a full story,
prints PASS/FAIL per step, then deletes everything it created.
"""
import random
import sys
from datetime import date, datetime, timedelta, timezone

import httpx
from bson import ObjectId

from app import otp
from app.config import get_settings
from app.database import get_db
from app.security import hash_password

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PASSWORD = "SmokeTest#2026"
results = {"pass": 0, "fail": 0}


def check(name, condition, detail=""):
    results["pass" if condition else "fail"] += 1
    print(("PASS  " if condition else "FAIL  ") + name + ("" if condition else f"   -> {detail}"))


TEST_TARGETS = []


def phone():
    p = "98" + "".join(random.choice("0123456789") for _ in range(8))
    TEST_TARGETS.append("+977" + p)
    return p


def email_address():
    e = "smoke" + "".join(random.choice("0123456789") for _ in range(10)) + "@example.test"  # never really emailed
    TEST_TARGETS.append(e)
    return e


def register(client, role, name):
    p = phone()
    e = email_address()
    # sign-up needs a verified email; the test makes the proof itself (the real code flow is tested further down)
    proof = otp.create_proof("register", e, get_settings().jwt_secret)
    r = client.post("/api/auth/register", json={"role": role, "full_name": name, "phone": p, "email": e, "password": PASSWORD, "proof_token": proof})
    assert r.status_code == 201, r.text
    d = r.json()
    return {"id": d["user"]["id"], "h": {"Authorization": "Bearer " + d["access_token"]}, "phone": p}


def main():
    db = get_db()
    created_users = []
    guide_backup = None
    c = httpx.Client(base_url=BASE, timeout=20)
    try:
        c.get("/health").raise_for_status()
        farmer = register(c, "farmer", "Smoke Farmer")
        b1 = register(c, "buyer", "Smoke Buyer One")
        b2 = register(c, "buyer", "Smoke Buyer Two")
        b3 = register(c, "buyer", "Smoke Buyer Three")  # for offers and complaints (3 Dec 2026)
        created_users += [farmer["id"], b1["id"], b2["id"], b3["id"]]

        # admin is created straight in the database (the API never lets anyone register as admin)
        ap = phone()
        now = datetime.now(timezone.utc)
        admin_id = db.users.insert_one({
            "role": "admin", "full_name": "Smoke Admin", "phone": "+977" + ap,
            "password_hash": hash_password(PASSWORD), "language": "en", "status": "active",
            "created_at": now, "updated_at": now}).inserted_id
        created_users.append(str(admin_id))
        tok = c.post("/api/auth/login", json={"identifier": ap, "password": PASSWORD}).json()["access_token"]
        admin = {"id": str(admin_id), "h": {"Authorization": "Bearer " + tok}}

        def call(method, url, who, **kw):
            return c.request(method, url, headers=who["h"], **kw)

        # ---- listing (since 4 Dec 2026 the photos come WITH the harvest; publishing needs at least one)
        import base64 as _b64
        jpg = _b64.b64encode(b"\xff\xd8\xff\xe0" + b"j" * 1000).decode()
        new_harvest = {"crop": "tomato", "quantity": 100, "unit": "kg", "price_per_unit": 60,
                       "ready_date": (date.today() + timedelta(days=3)).isoformat(), "district": "Ilam"}
        r = call("POST", "/api/listings", farmer, json={**new_harvest, "publish": True})
        check("publishing a harvest without a photo is refused (422)", r.status_code == 422 and "photo" in r.text, r.text)
        r = call("POST", "/api/listings", farmer, json={**new_harvest, "publish": False})
        check("a draft may have no photo (201)", r.status_code == 201 and r.json()["status"] == "draft", r.text)
        draft_id = r.json()["id"]
        r = call("POST", f"/api/listings/{draft_id}/status", farmer, json={"status": "active"})
        check("that draft cannot be published until it has a photo (409)", r.status_code == 409, r.text)
        call("POST", f"/api/listings/{draft_id}/photos", farmer, json={"image_b64": jpg})
        r = call("POST", f"/api/listings/{draft_id}/status", farmer, json={"status": "active"})
        check("with a photo the draft can be published", r.status_code == 200 and r.json()["status"] == "active", r.text)
        call("POST", f"/api/listings/{draft_id}/status", farmer, json={"status": "closed"})
        r = call("POST", "/api/listings", farmer, json={**new_harvest, "publish": True, "photos": [jpg]})
        check("farmer publishes listing with its photo (201)", r.status_code == 201 and len(r.json()["photo_ids"]) == 1, r.text)
        lid = r.json()["id"]
        first_photo = r.json()["photo_ids"][0]
        check("exact stock numbers", r.json()["quantity_remaining"] == 100 and r.json()["quantity_reserved"] == 0)

        def listing():
            return call("GET", f"/api/listings/{lid}", farmer).json()

        # ---- order + reservation
        r = call("POST", "/api/orders", b1, json={"listing_id": lid, "quantity": 40})
        check("buyer1 orders 40 kg (201)", r.status_code == 201, r.text)
        o1 = r.json()
        check("order code and amount", o1["code"].startswith("KS") and o1["amount_due"] == 2400.0, str(o1))
        check("phones hidden before accept", o1["farmer_phone"] is None and o1["buyer_phone"] is None)
        check("stock reserved", listing()["quantity_remaining"] == 60 and listing()["quantity_reserved"] == 40)
        check("duplicate open order blocked (409)", call("POST", "/api/orders", b1, json={"listing_id": lid, "quantity": 1}).status_code == 409)
        check("over-ordering blocked (409)", call("POST", "/api/orders", b2, json={"listing_id": lid, "quantity": 70}).status_code == 409)
        r = call("POST", "/api/orders", b2, json={"listing_id": lid, "quantity": 60})
        check("buyer2 orders the last 60 kg", r.status_code == 201, r.text)
        o2 = r.json()
        browse = call("GET", "/api/listings?crop=tomato", b1).json()
        check("fully reserved listing leaves the browse list", lid not in [i["id"] for i in browse["items"]])
        check("stranger cannot read an order (404)", call("GET", f"/api/orders/{o1['id']}", b2).status_code == 404)

        # ---- reject frees stock
        r = call("POST", f"/api/orders/{o2['id']}/reject", farmer, json={"reason": "Too far"})
        check("farmer rejects order 2", r.status_code == 200 and r.json()["status"] == "rejected", r.text)
        check("rejected stock returns", listing()["quantity_remaining"] == 60 and listing()["quantity_reserved"] == 40)
        check("reject twice blocked (409)", call("POST", f"/api/orders/{o2['id']}/reject", farmer, json={}).status_code == 409)

        # ---- accept + payments
        r = call("POST", f"/api/orders/{o1['id']}/accept", farmer)
        check("farmer accepts order 1", r.status_code == 200 and r.json()["farmer_phone"] == "+977" + farmer["phone"], r.text)
        oid1 = o1["id"]

        def pay(who, amount, method="cash"):
            return call("POST", f"/api/orders/{oid1}/payments", who, json={"amount": amount, "method": method})

        r = pay(b1, 1000)
        check("buyer records Rs 1000 (waits for farmer)", r.status_code == 201 and r.json()["status"] == "recorded", r.text)
        p1 = r.json()["id"]
        o = call("GET", f"/api/orders/{oid1}", b1).json()
        check("recorded payment does not reduce balance yet", o["balance"] == 2400.0 and o["awaiting_confirmation"] == 1000.0)
        check("overpayment blocked (409)", pay(b1, 1500).status_code == 409)
        r = pay(b1, 1400)
        check("buyer records remaining Rs 1400", r.status_code == 201, r.text)
        p2 = r.json()["id"]
        check("buyer cannot confirm own payment (403)", call("POST", f"/api/payments/{p1}/confirm", b1).status_code == 403)
        r = call("POST", f"/api/payments/{p1}/confirm", farmer)
        check("farmer confirms Rs 1000", r.status_code == 200 and r.json()["status"] == "confirmed", r.text)
        o = call("GET", f"/api/orders/{oid1}", farmer).json()
        check("balance 1400, partial", o["balance"] == 1400.0 and o["payment_status"] == "partial", str(o))
        r = call("POST", f"/api/payments/{p2}/reject", farmer, json={"reason": "Not received"})
        check("farmer rejects the Rs 1400 claim", r.status_code == 200 and r.json()["status"] == "rejected", r.text)
        r = call("POST", f"/api/orders/{oid1}/payments", farmer, json={"amount": 1400, "method": "cash"})
        check("farmer records Rs 1400 received (confirmed at once)", r.status_code == 201 and r.json()["status"] == "confirmed", r.text)
        o = call("GET", f"/api/orders/{oid1}", farmer).json()
        check("order fully paid, still waiting for delivery", o["payment_status"] == "paid" and o["status"] == "accepted", str(o))
        check("cancel blocked once paid (409)", call("POST", f"/api/orders/{oid1}/cancel", b1, json={}).status_code == 409)
        hc1 = call("GET", f"/api/orders/{oid1}/handover-code", b1)
        check("buyer sees the handover code", hc1.status_code == 200 and len(hc1.json()["code"]) == 6, hc1.text)
        check("farmer cannot read the handover code (403)", call("GET", f"/api/orders/{oid1}/handover-code", farmer).status_code == 403)
        check("other buyer cannot read the handover code (404)", call("GET", f"/api/orders/{oid1}/handover-code", b2).status_code in (403, 404))
        wrong = "000000" if hc1.json()["code"] != "000000" else "111111"
        check("delivery with a wrong handover code blocked (403)", call("POST", f"/api/orders/{oid1}/deliver", farmer, json={"quantity": 40, "handover_code": wrong}).status_code == 403)
        check("delivery without a handover code rejected (422)", call("POST", f"/api/orders/{oid1}/deliver", farmer, json={"quantity": 40}).status_code == 422)
        check("short delivery below paid amount blocked (409)", call("POST", f"/api/orders/{oid1}/deliver", farmer, json={"quantity": 38, "handover_code": hc1.json()["code"]}).status_code == 409)

        # ---- deliver, confirm, complete
        r = call("POST", f"/api/orders/{oid1}/deliver", farmer, json={"quantity": 40, "handover_code": hc1.json()["code"]})
        check("farmer records delivery of 40 kg", r.status_code == 200 and r.json()["status"] == "delivered", r.text)
        l = listing()
        check("stock moved reserved -> sold", l["quantity_sold"] == 40 and l["quantity_reserved"] == 0 and l["quantity_remaining"] == 60, str(l))
        r = call("POST", f"/api/orders/{oid1}/delivery/confirm", b1)
        check("buyer confirms delivery -> order completes", r.status_code == 200 and r.json()["status"] == "completed", r.text)

        # ---- ratings
        r = call("POST", f"/api/orders/{oid1}/rating", farmer, json={"stars": 5, "comment": "Pays on time"})
        check("farmer rates buyer (201)", r.status_code == 201, r.text)
        rid = r.json()["id"]
        check("second rating blocked (409)", call("POST", f"/api/orders/{oid1}/rating", farmer, json={"stars": 1}).status_code == 409)
        # buyers rate farmers since 3 Dec 2026 (Proposed): only after confirming the vegetables arrived
        r = call("POST", f"/api/orders/{oid1}/rating", b1, json={"stars": 4, "comment": "Fresh tomatoes"})
        check("buyer rates the farmer after confirming delivery (201)", r.status_code == 201, r.text)
        check("buyer's second rating blocked (409)", call("POST", f"/api/orders/{oid1}/rating", b1, json={"stars": 1}).status_code == 409)
        check("a stranger cannot rate the order (404)", call("POST", f"/api/orders/{oid1}/rating", b2, json={"stars": 1}).status_code == 404)
        frep = call("GET", f"/api/farmers/{farmer['id']}/reputation", b2).json()
        check("farmer reputation shows the buyer's 4 stars, no buyer name",
              frep.get("average_stars") == 4.0 and frep.get("ratings_count") == 1 and "Smoke Buyer" not in str(frep.get("recent_comments")), str(frep))
        check("listing shows the farmer's stars", listing().get("farmer_stars") == 4.0 and listing().get("farmer_ratings") == 1)
        check("order says it is already rated (after logging in again too)", call("GET", f"/api/orders/{oid1}", farmer).json().get("rated_by_me") is True)
        check("buyer's copy says the buyer rated too", call("GET", f"/api/orders/{oid1}", b1).json().get("rated_by_me") is True)
        check("other buyer's order is not marked rated", call("GET", "/api/orders", b2).json()["items"][0].get("rated_by_me") is False)
        rep = call("GET", f"/api/buyers/{b1['id']}/reputation", farmer).json()
        check("reputation shows 5.0 / 1 rating / 1 completed", rep["average_stars"] == 5.0 and rep["ratings_count"] == 1 and rep["orders_completed"] == 1, str(rep))

        # ---- photos
        r = call("DELETE", f"/api/listings/{lid}/photos/{first_photo}", farmer)
        check("the only photo of a published harvest cannot be removed (409)", r.status_code == 409, r.text)
        r = call("POST", f"/api/listings/{lid}/photos", farmer, json={"image_b64": jpg})
        check("farmer adds a photo", r.status_code == 201 and len(r.json()["photo_ids"]) == 2, r.text)
        pid_photo = r.json()["id"]
        check("non-JPEG photo rejected (422)", call("POST", f"/api/listings/{lid}/photos", farmer, json={"image_b64": _b64.b64encode(b"\x89PNG" + b"p" * 1000).decode()}).status_code == 422)
        check("buyer cannot add a photo (403)", call("POST", f"/api/listings/{lid}/photos", b1, json={"image_b64": jpg}).status_code == 403)
        g = call("GET", f"/api/photos/{pid_photo}", b1)
        check("buyer can see the photo", g.status_code == 200 and g.headers.get("content-type") == "image/jpeg" and len(g.content) == 1004)
        check("listing shows its photo id", pid_photo in call("GET", f"/api/listings/{lid}", b1).json()["photo_ids"])
        for _ in range(3):  # up to 5 photos since 3 Dec 2026 (3 before); 2 are there already
            call("POST", f"/api/listings/{lid}/photos", farmer, json={"image_b64": jpg})
        check("sixth photo blocked (409)", call("POST", f"/api/listings/{lid}/photos", farmer, json={"image_b64": jpg}).status_code == 409)
        info = call("GET", f"/api/listings/{lid}", b1).json().get("photos", [])
        check("each photo says when it was added", len(info) == 5 and all(i.get("added_at") for i in info), str(info)[:200])
        check("buyer cannot remove a photo (403)", call("DELETE", f"/api/listings/{lid}/photos/{pid_photo}", b1).status_code == 403)
        r = call("DELETE", f"/api/listings/{lid}/photos/{pid_photo}", farmer)
        check("farmer removes a photo", r.status_code == 200 and pid_photo not in r.json()["photo_ids"] and len(r.json()["photo_ids"]) == 4, r.text)
        check("removed photo is gone (404)", call("GET", f"/api/photos/{pid_photo}", b1).status_code == 404)

        # ---- profile pictures (Proposed, 4 Dec 2026): ready-made picture, own photo, remove, who may see them
        r = call("PUT", "/api/me/avatar/preset", b1, json={"preset": 2})
        check("buyer chooses ready-made picture 2", r.status_code == 200 and r.json()["avatar"] == "preset:2", r.text)
        check("/api/me shows the picture", call("GET", "/api/me", b1).json().get("avatar") == "preset:2")
        check("there is no ready-made picture 5 (422)", call("PUT", "/api/me/avatar/preset", b1, json={"preset": 5}).status_code == 422)
        call("PUT", "/api/me/avatar/preset", b3, json={"preset": 1})
        r = call("PUT", "/api/me/avatar/photo", farmer, json={"image_b64": jpg})
        check("farmer uploads a profile photo", r.status_code == 200 and str(r.json()["avatar"]).startswith("photo:"), r.text)
        big = _b64.b64encode(b"\xff\xd8\xff\xe0" + b"j" * 61000).decode()
        check("too-large profile photo refused (422)", call("PUT", "/api/me/avatar/photo", farmer, json={"image_b64": big}).status_code == 422)
        g = call("GET", f"/api/users/{farmer['id']}/avatar", b2)
        check("a buyer sees the photo of a farmer with an open listing", g.status_code == 200 and g.headers.get("content-type") == "image/jpeg" and len(g.content) == 1004)
        keys = call("GET", "/api/avatars", farmer, params={"ids": f"{b1['id']},{b3['id']}"}).json().get("items")
        check("farmer sees the buyer with an order, not a stranger", keys == {b1["id"]: "preset:2", b3["id"]: None}, str(keys))
        keys = call("GET", "/api/avatars", admin, params={"ids": b3["id"]}).json().get("items")
        check("admin sees every picture", keys == {b3["id"]: "preset:1"}, str(keys))
        r = call("DELETE", "/api/me/avatar", farmer)
        check("farmer removes the picture (initials again)", r.status_code == 200 and r.json()["avatar"] is None, r.text)
        check("removed profile photo is gone (404)", call("GET", f"/api/users/{farmer['id']}/avatar", b2).status_code == 404)

        # ---- updates (notifications)
        r = call("GET", "/api/notifications", farmer)
        kinds = [i["kind"] for i in r.json()["items"]] if r.status_code == 200 else []
        check("farmer sees updates (new order requests)", r.status_code == 200 and r.json()["unread"] > 0 and "requested" in kinds, r.text[:300])
        check("buyer sees updates (accepted)", "accepted" in [i["kind"] for i in call("GET", "/api/notifications", b1).json()["items"]])
        check("admin has no updates list (403)", call("GET", "/api/notifications", admin).status_code == 403)
        check("mark updates as seen", call("POST", "/api/notifications/seen", farmer).status_code == 200)
        check("unread is zero after seen", call("GET", "/api/notifications", farmer).json()["unread"] == 0)

        # ---- crop scan (works with or without an installed model)
        r = call("GET", "/api/scan/status", farmer)
        check("scan status available to farmer", r.status_code == 200 and "ready" in r.json(), r.text)
        check("buyer cannot use scan (403)", call("GET", "/api/scan/status", b1).status_code == 403)
        ready = r.json().get("ready")
        if not ready:
            r = call("POST", "/api/scan", farmer, json={"image_b64": jpg})
            check("scan answers 503 without a model, never crashes", r.status_code == 503, r.text[:200])
        else:
            # `jpg` above is only the JPEG start bytes + filler (enough for listing photos). The scan really opens
            # the picture, so it needs a real one: a plain green 224 x 224 JPEG made here. This checks that the
            # model runs inside the server and answers; it says nothing about how accurate it is on real leaves.
            import io

            from PIL import Image

            buf = io.BytesIO()
            Image.new("RGB", (224, 224), (60, 140, 60)).save(buf, format="JPEG", quality=85)
            real_jpg = _b64.b64encode(buf.getvalue()).decode()
            r = call("POST", "/api/scan", farmer, json={"image_b64": real_jpg, "crop": "tomato"})
            body = r.json() if r.status_code == 200 else {}
            check("scan answers a real JPEG with guesses",
                  r.status_code == 200 and bool(body.get("predictions")) and body.get("verdict") in ("likely", "unsure", "not_sure")
                  and all(p["crop"] == "tomato" for p in body["predictions"]), r.text[:200])
            from app.scan_engine import MODELS_DIR   # same Mac as the server
            if (MODELS_DIR / "tomato_scan.onnx").is_file():   # tomato-only model installed (2 Dec 2026)
                check("scan with crop = tomato uses the tomato-only model", body.get("model") == "tomato_scan", str(body.get("model")))
            # tomato only (8 Dec 2026): a photo sent without a crop is checked as tomato
            r = call("POST", "/api/scan", farmer, json={"image_b64": real_jpg})
            check("scan without a crop answers as tomato (tomato only)",
                  r.status_code == 200 and all(p["crop"] == "tomato" for p in r.json()["predictions"]), r.text[:200])
            check("scan status offers tomato only", call("GET", "/api/scan/status", farmer).json().get("crops") == ["tomato"])
            r = call("POST", "/api/scan", farmer, json={"image_b64": jpg})
            check("scan refuses a broken JPEG with a clear message (422)", r.status_code == 422 and "could not be read" in r.text, r.text[:200])
        check("scan rejects a PNG (422)", call("POST", "/api/scan", farmer, json={"image_b64": _b64.b64encode(b"\x89PNG" + b"p" * 1000).decode()}).status_code == 422)
        check("scan rejects an unknown crop (422)", call("POST", "/api/scan", farmer, json={"image_b64": jpg, "crop": "banana"}).status_code == 422)
        r = call("POST", "/api/scan", farmer, json={"image_b64": jpg, "crop": "potato"})
        check("scan refuses potato: tomato only (422)", r.status_code == 422 and "Only tomato" in r.text, r.text[:200])

        # ---- dispute and admin settlement
        r = call("POST", "/api/orders", b2, json={"listing_id": lid, "quantity": 10})
        o3 = r.json()
        call("POST", f"/api/orders/{o3['id']}/accept", farmer)
        check("farmer cannot use the admin delivery route (403)", call("POST", f"/api/orders/{o3['id']}/deliver/admin", farmer, json={"quantity": 10, "note": "no code"}).status_code == 403)
        check("admin delivery needs a reason (422)", call("POST", f"/api/orders/{o3['id']}/deliver/admin", admin, json={"quantity": 10}).status_code == 422)
        r = call("POST", f"/api/orders/{o3['id']}/deliver/admin", admin, json={"quantity": 10, "note": "Buyer could not show the code"})
        check("admin records the delivery for the farmer", r.status_code == 200 and r.json()["status"] == "delivered", r.text)
        r = call("POST", f"/api/orders/{o3['id']}/delivery/dispute", b2, json={"note": "Only 8 kg arrived"})
        check("buyer disputes delivery", r.status_code == 200 and r.json()["delivery"]["disputed"] is True, r.text)
        check("farmer cannot settle (403)", call("POST", f"/api/orders/{o3['id']}/delivery/resolve", farmer, json={"note": "fine fine"}).status_code == 403)
        check("admin cannot raise quantity (422)", call("POST", f"/api/orders/{o3['id']}/delivery/resolve", admin, json={"note": "raise it", "quantity": 12}).status_code == 422)
        r = call("POST", f"/api/orders/{o3['id']}/delivery/resolve", admin, json={"note": "Checked: 8 kg delivered", "quantity": 8})
        check("admin settles at 8 kg", r.status_code == 200 and r.json()["amount_due"] == 480.0 and r.json()["status"] == "delivered", r.text)
        l = listing()
        check("settled stock returns to listing", l["quantity_sold"] == 48 and l["quantity_remaining"] == 52, str(l))
        r = call("POST", f"/api/orders/{o3['id']}/payments", farmer, json={"amount": 480, "method": "cash"})
        check("farmer records Rs 480 cash", r.status_code == 201, r.text)
        pid3 = r.json()["id"]
        o = call("GET", f"/api/orders/{o3['id']}", b2).json()
        check("order 3 completes after settlement + full payment", o["status"] == "completed", str(o))
        check("void on a completed order blocked (409)", call("POST", f"/api/payments/{pid3}/void", admin, json={"reason": "testing void"}).status_code == 409)

        # ---- summary, hide rating, listing edit guards
        s = call("GET", "/api/orders/summary", farmer).json()
        check("farmer summary", s["orders_by_status"].get("completed") == 2 and s["total_due"] == 2880.0 and s["total_balance"] == 0.0, str(s))
        check("hide rating (admin)", call("POST", f"/api/ratings/{rid}/hide", admin, json={"reason": "smoke test"}).status_code == 200)
        rep = call("GET", f"/api/buyers/{b1['id']}/reputation", farmer).json()
        check("hidden rating no longer counts", rep["ratings_count"] == 0 and rep["average_stars"] is None, str(rep))
        check("quantity below sold blocked (409)", call("PATCH", f"/api/listings/{lid}", farmer, json={"quantity": 5}).status_code == 409)
        check("crop change blocked after sales (409)", call("PATCH", f"/api/listings/{lid}", farmer, json={"crop": "potato"}).status_code == 409)
        r = call("PATCH", f"/api/listings/{lid}", farmer, json={"quantity": 50})
        check("quantity 50 allowed (remaining 2)", r.status_code == 200 and r.json()["quantity_remaining"] == 2.0, r.text)
        check("admin activity logged", db.admin_activity.count_documents({"admin_id": admin_id}) == 3)

        # ---- price offers / bargaining (Proposed, 3 Dec 2026)
        r = call("POST", "/api/listings", farmer, json={
            "crop": "potato", "quantity": 50, "unit": "kg", "price_per_unit": 40,
            "ready_date": (date.today() + timedelta(days=2)).isoformat(), "district": "Jhapa", "publish": True,
            "photos": [jpg]})
        bid_lid = r.json()["id"]

        def offer(who, price, qty=10, note=None):
            return call("POST", "/api/offers", who, json={"listing_id": bid_lid, "quantity": qty, "price": price, "note": note})

        check("offer below half the listed price refused (422)", offer(b1, 19.99).status_code == 422)
        check("offer at the listed price refused (422)", offer(b1, 40).status_code == 422)
        check("farmer cannot make an offer (403)", offer(farmer, 30).status_code == 403)
        r = offer(b1, 30, note="I can collect today")
        check("buyer offers Rs 30 for 10 kg (201)", r.status_code == 201 and r.json()["status"] == "open" and r.json()["turn"] == "farmer", r.text)
        of1 = r.json()["id"]
        check("offer code and note", r.json()["code"].startswith("OF") and r.json()["moves"][0]["note"] == "I can collect today")
        check("second open offer on the same listing blocked (409)", offer(b1, 31).status_code == 409)
        check("a stranger cannot read the offer (404)", call("GET", f"/api/offers/{of1}", b2).status_code == 404)
        check("offers hold no stock", call("GET", f"/api/listings/{bid_lid}", b1).json()["quantity_remaining"] == 50)
        check("buyer cannot counter out of turn (422)", call("POST", f"/api/offers/{of1}/counter", b1, json={"price": 32}).status_code == 422)
        check("buyer cannot accept own offer (409)", call("POST", f"/api/offers/{of1}/accept", b1).status_code == 409)
        check("farmer counter above the listed price refused (422)", call("POST", f"/api/offers/{of1}/counter", farmer, json={"price": 41}).status_code == 422)
        r = call("POST", f"/api/offers/{of1}/counter", farmer, json={"price": 36, "note": "Best I can do"})
        check("farmer counters Rs 36", r.status_code == 200 and r.json()["turn"] == "buyer" and r.json()["price_on_table"] == 36.0, r.text)
        check("buyer cannot go below own last offer (422)", call("POST", f"/api/offers/{of1}/counter", b1, json={"price": 29}).status_code == 422)
        r = call("POST", f"/api/offers/{of1}/counter", b1, json={"price": 33})
        check("buyer counters Rs 33", r.status_code == 200 and r.json()["my_offers_left"] == 1, r.text)
        check("buyer sees the farmer's counter in Updates", "offer_counter" in [i["kind"] for i in call("GET", "/api/notifications", b1).json()["items"]])
        fk = [i["kind"] for i in call("GET", "/api/notifications", farmer).json()["items"]]
        check("farmer sees the offer and the counter in Updates", "offer_new" in fk and "offer_counter" in fk, str(fk))
        r = call("POST", f"/api/offers/{of1}/accept", farmer)
        body = r.json() if r.status_code == 200 else {}
        check("farmer accepts Rs 33: an order is made", r.status_code == 200 and body.get("status") == "agreed" and (body.get("order_code") or "").startswith("KS"), r.text)
        bo = call("GET", f"/api/orders/{body.get('order_id')}", b1).json()
        check("the order uses the agreed price, already accepted",
              bo.get("status") == "accepted" and bo.get("price_per_unit") == 33.0 and bo.get("listed_price_per_unit") == 40.0
              and bo.get("amount_due") == 330.0 and bo.get("offer_code") == body.get("code"), str(bo)[:300])
        check("phones are shown once the price is agreed", bo.get("farmer_phone") == "+977" + farmer["phone"])
        check("agreed stock is reserved", call("GET", f"/api/listings/{bid_lid}", b1).json()["quantity_reserved"] == 10)
        check("buyer sees 'price agreed' in Updates", "price_agreed" in [i["kind"] for i in call("GET", "/api/notifications", b1).json()["items"]])
        check("an agreed offer cannot be answered again (409)", call("POST", f"/api/offers/{of1}/accept", farmer).status_code == 409)
        check("no offer while an order on the listing is open (409)", offer(b1, 30).status_code == 409)

        # ---- messages on an order (Proposed, 3 Dec 2026): ready-made or typed, inside the app only
        mo = body.get("order_id")
        r = call("POST", f"/api/orders/{mo}/messages", b1, json={"quick": "coming_now"})
        check("buyer sends a ready-made message (201)", r.status_code == 201 and r.json()["quick"] == "coming_now", r.text)
        r = call("POST", f"/api/orders/{mo}/messages", farmer, json={"text": "  Come  after 10, please "})
        check("farmer sends a typed message, spaces cleaned (201)", r.status_code == 201 and r.json()["text"] == "Come after 10, please", r.text)
        page = call("GET", f"/api/orders/{mo}/messages", b1).json()
        check("buyer reads both messages in order, own marked",
              [(m["by_role"], m["mine"]) for m in page.get("items", [])] == [("buyer", True), ("farmer", False)]
              and page.get("can_write") is True and "coming_now" in page.get("quick_replies", []), str(page)[:300])
        check("a farmer cannot send a buyer's ready-made message (422)", call("POST", f"/api/orders/{mo}/messages", farmer, json={"quick": "coming_now"}).status_code == 422)
        check("a message over 200 characters is refused (422)", call("POST", f"/api/orders/{mo}/messages", b1, json={"text": "a" * 201}).status_code == 422)
        check("another buyer cannot read the messages (404)", call("GET", f"/api/orders/{mo}/messages", b2).status_code == 404)
        check("the admin cannot read messages of an order nobody reported (403)", call("GET", f"/api/orders/{mo}/messages", admin).status_code == 403)
        msg = [i for i in call("GET", "/api/notifications", farmer).json()["items"] if i["kind"] == "message"]
        check("farmer sees the buyer's message in Updates", len(msg) == 1 and msg[0]["quick"] == "coming_now", str(msg))

        # ---- calls inside the app (Proposed, 3-4 Dec 2026): the server only passes on the WebRTC set-up texts
        sdp_offer = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
        sdp_answer = "v=0\r\no=- 3 4 IN IP4 127.0.0.1\r\ns=-\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
        cfg = call("GET", "/api/calls/config", b1)
        check("call settings readable (ring time, helper servers)", cfg.status_code == 200 and cfg.json()["ring_seconds"] > 0, cfg.text)
        r = call("POST", f"/api/orders/{mo}/calls", b1, json={"sdp": sdp_offer})
        check("buyer starts a call in the app (201, ringing)", r.status_code == 201 and r.json()["status"] == "ringing", r.text)
        cid = r.json().get("id")
        ring = call("GET", "/api/calls/incoming", farmer).json().get("call") or {}
        check("the farmer's app sees the call ringing, with the offer", ring.get("id") == cid and (ring.get("sdp") or "").startswith("v=0"), str(ring)[:200])
        check("another buyer cannot see or join the call (404)", call("GET", f"/api/calls/{cid}", b2).status_code == 404)
        check("a second call while this one rings is refused (409)", call("POST", f"/api/orders/{mo}/calls", farmer, json={"sdp": sdp_offer}).status_code == 409)
        r = call("POST", f"/api/calls/{cid}/answer", farmer, json={"sdp": sdp_answer})
        check("farmer answers", r.status_code == 200 and r.json()["status"] == "answered", r.text)
        got = call("GET", f"/api/calls/{cid}", b1).json()
        check("the buyer receives the farmer's answer", got.get("status") == "answered" and (got.get("sdp") or "").startswith("v=0"), str(got)[:200])
        r = call("POST", f"/api/calls/{cid}/end", b1)
        check("buyer hangs up (ended)", r.status_code == 200 and r.json()["status"] == "ended", r.text)
        kept = db.calls.find_one({"_id": ObjectId(cid)}) or {}
        check("the set-up texts (network addresses) are blanked after the call", kept.get("offer_sdp") is None and kept.get("answer_sdp") is None)
        r = call("POST", f"/api/orders/{mo}/calls", farmer, json={"sdp": sdp_offer})
        cid2 = r.json().get("id")
        call("POST", f"/api/calls/{cid2}/end", farmer)  # the farmer gives up while it rings
        missed = [i for i in call("GET", "/api/notifications", b1).json()["items"] if i["kind"] == "call_missed"]
        check("a call nobody picked up shows as a missed call in the buyer's Updates", len(missed) == 1 and missed[0]["other_name"] == "Smoke Farmer", str(missed))
        r = offer(b2, 25)
        of2 = r.json()["id"]
        check("farmer cannot withdraw a buyer's offer (403)", call("POST", f"/api/offers/{of2}/withdraw", farmer, json={}).status_code == 403)
        r = call("POST", f"/api/offers/{of2}/decline", farmer, json={"note": "Too low"})
        check("farmer declines the second offer", r.status_code == 200 and r.json()["status"] == "declined", r.text)
        check("buyer sees the decline in Updates", "offer_declined" in [i["kind"] for i in call("GET", "/api/notifications", b2).json()["items"]])
        check("a declined offer cannot be accepted (409)", call("POST", f"/api/offers/{of2}/accept", b2).status_code == 409)
        of3 = offer(b2, 26).json()["id"]
        db.offers.update_one({"_id": ObjectId(of3)}, {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(minutes=1)}})
        r = call("GET", f"/api/offers/{of3}", b2)
        check("an offer nobody answered in 48 h ends by itself", r.status_code == 200 and r.json()["status"] == "expired", r.text)
        check("an expired offer cannot be accepted (409)", call("POST", f"/api/offers/{of3}/accept", farmer).status_code == 409)
        r = offer(b3, 28)
        of4 = r.json()["id"]
        check("buyer withdraws an offer", call("POST", f"/api/offers/{of4}/withdraw", b3, json={}).json().get("status") == "withdrawn")
        of5 = offer(b3, 29).json()["id"]
        lst = call("GET", "/api/offers", farmer, params={"state": "open"}).json()
        check("farmer's open offers list says one waits for an answer", lst["total"] == 1 and lst["waiting_for_me"] == 1, str(lst)[:200])

        # ---- complaints (Proposed, 3 Dec 2026)
        def complain(who, target_type, target_id, reason, note=None, order_id=None):
            return call("POST", "/api/complaints", who, json={"target_type": target_type, "target_id": target_id, "reason": reason, "note": note,
                                                           "order_id": order_id})

        r = complain(b2, "user", farmer["id"], "not_as_shown", "Cabbage was rotten")
        check("buyer reports the farmer they ordered from (201)", r.status_code == 201 and r.json()["code"].startswith("CP"), r.text)
        cp1 = r.json()["id"]
        check("the same report twice is blocked (409)", complain(b2, "user", farmer["id"], "rude_or_abusive").status_code == 409)
        check("a reason that does not fit is refused (422)", complain(b1, "user", farmer["id"], "did_not_pay").status_code == 422)
        check("'other' needs a note (422)", complain(b1, "user", farmer["id"], "other").status_code == 422)
        check("a buyer cannot report another buyer (403)", complain(b1, "user", b2["id"], "rude_or_abusive").status_code == 403)
        r = complain(b3, "listing", bid_lid, "fake_listing", "Never at the place")
        check("a buyer reports a listing (201)", r.status_code == 201 and "Potato" in r.json()["target_name"], r.text)
        cp2 = r.json()["id"]
        check("farmer cannot report own listing (404)", complain(farmer, "listing", bid_lid, "other", "test it").status_code == 404)
        r = complain(farmer, "user", b3["id"], "rude_or_abusive", "Shouted on the phone")
        check("farmer reports a buyer who made an offer (201)", r.status_code == 201, r.text)
        cp3 = r.json()["id"]
        r = complain(farmer, "user", b1["id"], "did_not_pay", "Late", order_id=mo)  # about the bargained order
        cp4 = r.json()["id"]
        check("only admins see the review list (403)", call("GET", "/api/admin/complaints", farmer).status_code == 403)
        lst = call("GET", "/api/admin/complaints", admin).json()
        mine = {i["id"]: i for i in lst["items"]}
        check("admin sees the open complaints with the reporter", cp1 in mine and mine[cp1]["reporter_name"] == "Smoke Buyer Two", str(lst)[:300])
        check("admin sees how many are open about the same farmer", mine.get(cp1, {}).get("open_about_same") == 2)
        check("the admin list gives the reported order's id", mine.get(cp4, {}).get("order_id") == mo, str(mine.get(cp4))[:200])
        r = call("GET", f"/api/orders/{mo}/messages", admin)
        check("the admin reads the messages of a reported order", r.status_code == 200 and len(r.json()["items"]) == 2 and r.json()["can_write"] is False, r.text[:200])
        check("the admin's reading is in the activity log", "order_messages_read" in [a["action"] for a in call("GET", "/api/admin/activity", admin).json()["items"]])
        check("reporter's list hides the reporter fields", call("GET", "/api/complaints/mine", b2).json()["items"][0].get("reporter_name") is None)
        check("pausing only works on a listing (422)", call("POST", f"/api/admin/complaints/{cp1}/action", admin, json={"action": "pause_listing", "reason": "x test"}).status_code == 422)
        r = call("POST", f"/api/admin/complaints/{cp1}/action", admin, json={"action": "warn", "reason": "Please send what the photos show"})
        check("admin warns the farmer", r.status_code == 200 and r.json()["status"] == "warned", r.text)
        check("a handled complaint cannot be handled again (409)", call("POST", f"/api/admin/complaints/{cp1}/action", admin, json={"action": "dismiss", "reason": "again"}).status_code == 409)
        fitems = call("GET", "/api/notifications", farmer).json()["items"]
        warn = [i for i in fitems if i["kind"] == "warning"]
        check("farmer sees the warning, not who reported", bool(warn) and warn[0]["note"] == "Please send what the photos show" and warn[0]["other_name"] == "Krishak Sathi", str(warn))
        check("reporter sees that action was taken", "complaint_actioned" in [i["kind"] for i in call("GET", "/api/notifications", b2).json()["items"]])
        fu = [u for u in call("GET", "/api/admin/users", admin, params={"q": "Smoke Farmer"}).json()["items"] if u["id"] == farmer["id"]]
        check("admin users list counts the warning", bool(fu) and fu[0]["warning_count"] == 1, str(fu))
        r = call("POST", f"/api/admin/complaints/{cp2}/action", admin, json={"action": "pause_listing", "reason": "Checking this listing"})
        check("admin pauses the reported listing", r.status_code == 200 and call("GET", f"/api/listings/{bid_lid}", farmer).json()["status"] == "paused", r.text)
        check("farmer sees the paused listing in Updates", "listing_paused_admin" in [i["kind"] for i in call("GET", "/api/notifications", farmer).json()["items"]])
        check("accepting an offer on a paused listing is refused (409)", call("POST", f"/api/offers/{of5}/accept", farmer).status_code == 409)
        r = call("POST", f"/api/admin/complaints/{cp4}/action", admin, json={"action": "dismiss", "reason": "Paid later"})
        check("admin dismisses a complaint", r.status_code == 200 and r.json()["status"] == "dismissed", r.text)
        check("reporter sees the complaint was closed", "complaint_closed" in [i["kind"] for i in call("GET", "/api/notifications", farmer).json()["items"]])
        r = call("POST", f"/api/admin/complaints/{cp3}/action", admin, json={"action": "suspend", "reason": "Abuse on the phone"})
        check("admin suspends the reported buyer", r.status_code == 200 and r.json()["target_user_status"] == "suspended", r.text)
        check("the suspended buyer is logged out (401)", call("GET", "/api/me", b3).status_code == 401)
        acts = [a["action"] for a in call("GET", "/api/admin/activity", admin).json()["items"]]
        check("every complaint action is in the admin activity log",
              all(a in acts for a in ("complaint_warned", "complaint_listing_paused", "complaint_dismissed", "complaint_suspended")), str(acts[:8]))
        labels = [a.get("target_label") for a in call("GET", "/api/admin/activity", admin).json()["items"] if a["action"] == "complaint_listing_paused"]
        check("the activity log names the paused listing", bool(labels) and "Potato" in (labels[0] or ""), str(labels))
        call("POST", f"/api/listings/{bid_lid}/status", farmer, json={"status": "closed"})
        check("closing a listing ends its open offers", call("GET", f"/api/offers/{of5}", farmer).json()["status"] == "ended")

        # ---- shop profile, nearby search, road route
        check("farmer cannot save a shop (403)", call("PUT", "/api/me/shop", farmer, json={"shop_name": "X shop", "district": "Ilam"}).status_code == 403)
        r = call("PUT", "/api/me/shop", b2, json={"shop_name": "Smoke Shop", "district": "Ilam", "latitude": 26.92, "longitude": 87.95})
        check("buyer saves shop with location", r.status_code == 200 and r.json()["latitude"] == 26.92, r.text)
        check("buyer reads own shop", call("GET", "/api/me/shop", b2).json()["shop_name"] == "Smoke Shop")
        r = call("POST", "/api/listings", farmer, json={
            "crop": "cabbage", "quantity": 20, "unit": "kg", "price_per_unit": 40,
            "ready_date": (date.today() + timedelta(days=2)).isoformat(), "district": "Ilam", "publish": True,
            "latitude": 26.9123, "longitude": 87.9345, "photos": [jpg]})
        check("farmer publishes listing with location (201)", r.status_code == 201, r.text)
        gid = r.json()["id"]
        r = call("GET", "/api/nearby/listings", b2, params={"radius_km": 25})
        found = [i for i in r.json().get("items", []) if i["listing"]["id"] == gid] if r.status_code == 200 else []
        check("nearby search finds it using the saved shop", len(found) == 1 and found[0]["distance_km"] < 10, r.text[:200])
        if found:
            seen = found[0]["listing"]
            check("buyer sees an approximate location, not the exact one",
                  (seen["latitude"], seen["longitude"]) != (26.9123, 87.9345) and seen["location_is_approximate"], str(seen))
        r = call("GET", "/api/nearby/listings", b2, params={"radius_km": 1, "latitude": 26.45, "longitude": 87.70})
        check("nothing found far away (south Jhapa)", r.status_code == 200 and r.json()["total"] == 0, r.text[:200])
        r = call("GET", "/api/nearby/listings", b2, params={"radius_km": 1, "latitude": 28.2, "longitude": 83.9})
        check("a place outside Ilam and Jhapa is refused (422)", r.status_code == 422, r.text[:200])
        check("a shop in another district is refused (422)", call("PUT", "/api/me/shop", b2, json={"shop_name": "Smoke Shop", "district": "Kaski"}).status_code == 422)
        # Several shops per buyer (Proposed, 4 Dec 2026): add a second shop, make it main, then remove it.
        r = call("POST", "/api/me/shops", b2, json={"shop_name": "Smoke Stall", "district": "Jhapa", "latitude": 26.644, "longitude": 87.989})
        check("buyer adds a second shop (201), not main", r.status_code == 201 and r.json()["is_main"] is False, r.text)
        stall = r.json().get("id")
        mine = call("GET", "/api/me/shops", b2).json()
        check("buyer lists two shops, the main one first",
              [s["shop_name"] for s in mine.get("items", [])] == ["Smoke Shop", "Smoke Stall"] and mine["items"][0]["is_main"], str(mine)[:200])
        check("farmer cannot list shops (403)", call("GET", "/api/me/shops", farmer).status_code == 403)
        check("another buyer cannot remove the shop (404)", call("DELETE", f"/api/me/shops/{stall}", b1).status_code == 404)
        r = call("POST", f"/api/me/shops/{stall}/main", b2)
        check("buyer makes the second shop main", r.status_code == 200 and r.json()["main_id"] == stall, r.text[:200])
        check("the old one-shop endpoint gives the main shop", call("GET", "/api/me/shop", b2).json()["shop_name"] == "Smoke Stall")
        r = call("GET", "/api/nearby/listings", b2, params={"radius_km": 5})
        check("Near me starts from the main shop", r.status_code == 200 and (r.json()["origin_latitude"], r.json()["origin_longitude"]) == (26.644, 87.989), r.text[:200])
        bm = call("GET", "/api/map", b2).json()
        check("buyer map: the main shop is 'me', the other shop is in my_shops",
              (bm.get("me") or {}).get("label") == "Smoke Stall" and [s["shop_name"] for s in bm.get("my_shops", [])] == ["Smoke Shop"], str(bm.get("my_shops"))[:200])
        r = call("PUT", f"/api/me/shops/{stall}", b2, json={"shop_name": "Smoke Stall (bus park)", "district": "Jhapa", "latitude": 26.644, "longitude": 87.989})
        check("buyer renames the second shop", r.status_code == 200 and r.json()["shop_name"] == "Smoke Stall (bus park)", r.text)
        r = call("DELETE", f"/api/me/shops/{stall}", b2)
        check("buyer removes the main shop; the other becomes main",
              r.status_code == 200 and [s["shop_name"] for s in r.json()["items"]] == ["Smoke Shop"] and r.json()["items"][0]["is_main"], r.text[:200])
        r = call("GET", "/api/nearby/route", b2, params={"listing_id": gid})
        check("route answers (osrm or straight-line fallback)", r.status_code == 200 and r.json()["source"] in ("osrm", "straight_line"), r.text)
        print("      route source:", r.json().get("source") if r.status_code == 200 else "?")

        # ---- crop reports, guides, input shops, nearby shops, manual price (PROPOSED extras)
        # ---- zone-based Guide (25 Nov 2026): my farm, practices from a verified CSV, amounts, report photo
        r = call("PUT", "/api/me/farm", farmer, json={"district": "Ilam", "municipality": "Suryodaya", "latitude": 26.91, "longitude": 87.93})
        check("farmer saves the farm; zone worked out", r.status_code == 200 and r.json()["zone"] == "mid_hills", r.text)
        print(f"      farm height source: {r.json().get('altitude_source')} ({r.json().get('altitude_m')} m)")
        check("buyer has no farm (403)", call("GET", "/api/me/farm", b1).status_code == 403)
        # several farms (26 Nov 2026): add, make main, remove a place, delete
        r = call("POST", "/api/me/farms", farmer, json={"name": "Smoke second farm", "district": "Jhapa", "latitude": 26.64, "longitude": 87.99})
        f2 = r.json().get("id") if r.status_code == 201 else None
        check("farmer adds a second farm (201)", bool(f2) and r.json()["is_main"] is False, r.text[:200])
        lst = call("GET", "/api/me/farms", farmer).json()
        check("farm list has both farms", len(lst.get("items", [])) == 2, str(lst)[:200])
        r = call("POST", f"/api/me/farms/{f2}/main", farmer)
        check("second farm made main; Guide follows it", r.status_code == 200 and call("GET", "/api/me/farm", farmer).json()["district"] == "Jhapa")
        r = call("PUT", f"/api/me/farms/{f2}", farmer, json={"name": "Smoke second farm", "district": "Jhapa"})
        check("farm place removed", r.status_code == 200 and r.json()["latitude"] is None, r.text[:200])
        r = call("DELETE", f"/api/me/farms/{f2}", farmer)
        check("second farm deleted; first is main again", r.status_code == 200 and len(r.json()["items"]) == 1
              and call("GET", "/api/me/farm", farmer).json()["district"] == "Ilam", r.text[:200])
        check("a farm in another district is refused (422)",
              call("POST", "/api/me/farms", farmer, json={"district": "Kaski"}).status_code == 422)
        smoke_csv = ("crop,group_ne,varieties,timing_high_hills,timing_mid_hills,timing_terai,compost,urea,dap,mop,row_cm,plant_cm,"
                     "seed_text,seed_min,seed_max,seed_unit,seedlings_per_ropani,days_to_harvest,notes,source,page,check_note\n"
                     "tomato,test,Smoke test variety,,फागुन-चैत,,1500-2000,8,7,5,75,45,7 ग्राम,7,7,g,,,,Smoke test source,1,\n")
        r = call("POST", "/api/admin/practices/import", admin, json={"csv": "crop,varieties,source,page\nmaize,x,s,1\n" + "", "publish": False})
        check("bad guidance CSV adds nothing", r.status_code == 200 and r.json()["added"] == 0 and r.json()["errors"], r.text)
        check("farmer cannot import guidance (403)", call("POST", "/api/admin/practices/import", farmer, json={"csv": smoke_csv}).status_code == 403)
        r = call("POST", "/api/admin/practices/import", admin, json={"csv": smoke_csv, "publish": False})
        check("admin imports a guidance row as a draft", r.status_code == 200 and r.json()["added"] + r.json()["updated"] == 1, r.text)
        mine = [p for p in call("GET", "/api/practices", admin, params={"all": "true", "crop": "tomato"}).json()["items"] if p["varieties"] == "Smoke test variety"]
        smoke_pid = mine[0]["id"] if mine else ""
        check("draft keeps source, page and months", bool(mine) and mine[0]["page"] == 1 and mine[0]["months"]["mid_hills"] == [11, 12])
        seen = call("GET", "/api/practices", farmer, params={"crop": "tomato"}).json()["items"]
        check("farmer does not see a draft", not any(p["id"] == smoke_pid for p in seen))
        call("POST", f"/api/admin/practices/{smoke_pid}/publish", admin, json={"published": True, "verified": True})
        page = call("GET", "/api/practices", farmer, params={"crop": "tomato"}).json()
        check("farmer sees it for their zone once published", page["zone"] == "mid_hills" and any(p["id"] == smoke_pid for p in page["items"]))
        check("not shown for a zone with no planting time", not any(p["id"] == smoke_pid for p in
              call("GET", "/api/practices", farmer, params={"crop": "tomato", "zone": "terai"}).json()["items"]))
        r = call("POST", f"/api/practices/{smoke_pid}/amounts", farmer, json={"area": 2, "unit": "ropani"})
        check("amounts for 2 ropani", r.status_code == 200 and r.json()["fertilizer_kg"]["compost"] == {"min": 3000, "max": 4000}
              and r.json()["seed"] == {"min": 14, "max": 14, "unit": "g"}, r.text)
        r = call("POST", "/api/admin/input-shops/import", admin, json={"csv": "name,district,products,phone\nSmoke Import Agrovet,Ilam,seeds,9800000000\n"})
        check("admin imports input shops from a CSV", r.status_code == 200 and r.json()["added"] + r.json()["updated"] == 1, r.text)
        r = call("POST", "/api/crop-reports", farmer, json={"crop": "tomato", "symptoms": "yellow spots on leaves", "duration": "days_3_7", "district": "Ilam"})
        check("farmer sends a crop report (201)", r.status_code == 201 and r.json()["status"] == "new", r.text)
        rep_id = r.json().get("id")
        check("buyer cannot send a crop report (403)", call("POST", "/api/crop-reports", b2, json={"crop": "tomato", "symptoms": "spots", "duration": "days_1_2"}).status_code == 403)
        check("farmer sees own report", any(i["id"] == rep_id for i in call("GET", "/api/crop-reports", farmer).json()["items"]))
        mine_rep = next((i for i in call("GET", "/api/crop-reports", farmer).json()["items"] if i["id"] == rep_id), {})
        check("report remembers the farm zone", mine_rep.get("zone") == "mid_hills")
        r = call("POST", f"/api/crop-reports/{rep_id}/photo", farmer, json={"image_b64": jpg})
        check("farmer adds a photo to the report", r.status_code == 200, r.text)
        rep_photo = r.json().get("photo_id")
        check("only one photo per report (409)", call("POST", f"/api/crop-reports/{rep_id}/photo", farmer, json={"image_b64": jpg}).status_code == 409)
        check("admin can see the report photo", call("GET", f"/api/photos/{rep_photo}", admin).status_code == 200)
        check("a buyer cannot see the report photo (404)", call("GET", f"/api/photos/{rep_photo}", b1).status_code == 404)
        check("buyer cannot read reports (403)", call("GET", "/api/crop-reports", b2).status_code == 403)
        r = call("POST", f"/api/admin/crop-reports/{rep_id}/status", admin, json={"status": "referred", "note": "sent to agriculture officer"})
        check("admin refers the report", r.status_code == 200 and r.json()["status"] == "referred", r.text)
        check("farmer cannot change report status (403)", call("POST", f"/api/admin/crop-reports/{rep_id}/status", farmer, json={"status": "reviewed", "note": "abc def"}).status_code == 403)

        guide_backup = db.guides.find_one({"crop": "green_beans"})
        r = call("PUT", "/api/admin/guides/green_beans", admin, json={"source": "Smoke test source 2026", "fertilizer": "smoke test text", "published": False})
        check("admin saves a draft guide", r.status_code == 200 and r.json()["published"] is False, r.text)
        check("farmer cannot see an unpublished guide (404)", call("GET", "/api/guides/green_beans", farmer).status_code == 404)
        call("PUT", "/api/admin/guides/green_beans", admin, json={"source": "Smoke test source 2026", "fertilizer": "smoke test text", "published": True})
        r = call("GET", "/api/guides/green_beans", farmer)
        check("farmer sees the published guide", r.status_code == 200 and r.json()["source"].startswith("Smoke test"), r.text)
        check("farmer cannot save a guide (403)", call("PUT", "/api/admin/guides/green_beans", farmer, json={"source": "abc def", "fertilizer": "x y"}).status_code == 403)

        r = call("POST", "/api/input-shops", admin, json={"name": "Smoke Agrovet", "district": "Ilam", "products": "seeds, compost"})
        check("admin adds an input shop (201)", r.status_code == 201, r.text)
        ishop = r.json().get("id")
        r = call("GET", "/api/input-shops", farmer, params={"q": "smoke agro"})
        check("farmer finds the input shop by search", any(i["id"] == ishop for i in r.json().get("items", [])), r.text[:200])
        # Input requests (added 25 Nov 2026): farmer asks the shop, admin passes it on, shop has it ready, collected.
        req = {"shop_id": ishop, "items": [{"name": "Tomato seed (Srijana)", "quantity": 2, "unit": "packet"},
                                           {"name": "Compost", "quantity": 50, "unit": "kg"}], "note": "Smoke test"}
        r = call("POST", "/api/input-orders", farmer, json=req)
        check("farmer sends an input request (201)", r.status_code == 201 and r.json().get("code", "").startswith("IN"), r.text)
        ir = r.json().get("id")
        check("buyer cannot send an input request (403)", call("POST", "/api/input-orders", b1, json=req).status_code == 403)
        r = call("GET", "/api/input-orders", admin, params={"status": "requested"})
        mine = [i for i in r.json().get("items", []) if i["id"] == ir]
        check("admin sees the request with the farmer's phone", bool(mine) and mine[0].get("farmer_phone"), r.text[:200])
        r = call("GET", "/api/input-orders", farmer)
        check("farmer sees own request without a phone", any(i["id"] == ir and i.get("farmer_phone") is None for i in r.json().get("items", [])))
        check("admin cannot skip to collected (409)",
              call("POST", f"/api/admin/input-orders/{ir}/status", admin, json={"status": "collected"}).status_code == 409)
        check("'not available' needs a reason (422)",
              call("POST", f"/api/admin/input-orders/{ir}/status", admin, json={"status": "not_available"}).status_code == 422)
        for step in ("forwarded", "ready"):
            r = call("POST", f"/api/admin/input-orders/{ir}/status", admin, json={"status": step})
            check(f"admin marks the request {step}", r.status_code == 200 and r.json()["status"] == step, r.text)
        check("farmer cannot cancel once ready (409)",
              call("POST", f"/api/input-orders/{ir}/cancel", farmer, json={}).status_code == 409)
        r = call("POST", f"/api/admin/input-orders/{ir}/status", admin, json={"status": "collected"})
        check("request collected; history has 4 steps", r.status_code == 200 and len(r.json()["history"]) == 4, r.text)
        r = call("POST", "/api/input-orders", farmer, json=req)
        ir2 = r.json().get("id")
        r = call("POST", f"/api/input-orders/{ir2}/cancel", farmer, json={"reason": "Bought elsewhere"})
        check("farmer cancels a new request", r.status_code == 200 and r.json()["status"] == "cancelled", r.text)
        check("input request steps are in the activity log",
              db.admin_activity.count_documents({"target_type": "input_order", "target_id": ObjectId(ir)}) == 3)

        call("POST", f"/api/admin/input-shops/{ishop}/active", admin, json={"active": False})
        r = call("GET", "/api/input-shops", farmer, params={"q": "smoke agro"})
        check("hidden input shop is not shown to farmers", not any(i["id"] == ishop for i in r.json().get("items", [])))
        check("no input request to a hidden shop (404)", call("POST", "/api/input-orders", farmer, json=req).status_code == 404)

        r = call("GET", "/api/nearby/shops", farmer, params={"latitude": 26.91, "longitude": 87.93, "radius_km": 25})
        names = [i["shop_name"] for i in r.json().get("items", [])] if r.status_code == 200 else []
        check("farmer finds the buyer shop nearby (positions rounded)", "Smoke Shop" in names, r.text[:200])
        check("buyer cannot search shops (403)", call("GET", "/api/nearby/shops", b2, params={"latitude": 26.91, "longitude": 87.93}).status_code == 403)

        # ---- maps (25 Nov 2026): one map per role, place search, admin "check and publish all" needs the tick
        r = call("GET", "/api/map", farmer, params={"radius_km": 30})
        fm = r.json() if r.status_code == 200 else {}
        check("farmer map starts at the farm", (fm.get("me") or {}).get("kind") == "farm", r.text[:200])
        check("farmer map shows the buyer shop without a phone",
              any(b["shop_name"] == "Smoke Shop" and "phone" not in b for b in fm.get("buyer_shops", [])))
        r = call("GET", "/api/map", b2, params={"radius_km": 30})
        bm = r.json() if r.status_code == 200 else {}
        check("buyer map starts at the shop", (bm.get("me") or {}).get("label") == "Smoke Shop", r.text[:200])
        check("buyer map shows the harvest, not other buyers", any(l["id"] == gid for l in bm.get("listings", [])) and bm.get("buyer_shops") == [])
        check("map outside Ilam and Jhapa is refused (422)", call("GET", "/api/map", b2, params={"latitude": 27.7, "longitude": 85.3}).status_code == 422)
        r = call("GET", "/api/places/search", farmer, params={"q": "Ilam"})
        check("place search answers (or says it is not available)", r.status_code in (200, 503), r.text[:200])
        print(f"      place search: {'%d places' % len(r.json()['items']) if r.status_code == 200 else 'not available (503)'}")
        drafts_before = db.crop_practices.count_documents({"published": {"$ne": True}})
        check("publish-all without the tick is refused (422)",
              call("POST", "/api/admin/practices/publish-all", admin, json={"i_checked_against_the_book": False}).status_code == 422)
        check("farmer cannot publish-all (403)",
              call("POST", "/api/admin/practices/publish-all", farmer, json={"i_checked_against_the_book": True}).status_code == 403)
        check("refused publish-all changed nothing", db.crop_practices.count_documents({"published": {"$ne": True}}) == drafts_before)

        # ---- tomato diseases and pests from the book (2 Dec 2026): drafts, checked before published, Bt held back
        check("farmer cannot load the book rows (403)", call("POST", "/api/admin/problems/load-book", farmer, json={}).status_code == 403)
        r = call("POST", "/api/admin/problems/load-book", admin, json={})
        check("admin loads the tomato book rows (new ones as drafts)", r.status_code == 200 and not r.json()["errors"], r.text[:300])
        r = call("GET", "/api/problems", admin, params={"all": "true", "crop": "tomato"})
        every = r.json()["items"] if r.status_code == 200 else []
        check("admin sees all 8 tomato problems", len(every) >= 8, r.text[:200])
        seen = call("GET", "/api/problems", farmer, params={"crop": "tomato"}).json()["items"]
        check("farmer sees only published problems", all(p["published"] for p in seen))
        check("farmer never sees a held medicine", all(not m["held"] for p in seen for m in p["medicines"]))
        check("buyer can read the tomato problems too", call("GET", "/api/problems", b2, params={"crop": "tomato"}).status_code == 200)
        draft = next((p for p in every if not p["verified"]), None)
        if draft:
            r = call("POST", f"/api/admin/problems/{draft['id']}/publish", admin, json={"published": True})
            check("publishing an unchecked problem is refused (422)", r.status_code == 422, r.text[:200])
            check("farmer cannot open an unpublished problem (404)",
                  draft["published"] or call("GET", f"/api/problems/{draft['id']}", farmer).status_code == 404)
        check("farmer cannot publish a problem (403)",
              call("POST", "/api/admin/problems/tomato-T1/publish", farmer, json={"published": True, "verified": True}).status_code == 403)

        r = call("POST", "/api/admin/market-prices", admin, json={"item_name_ne": "स्मोक परीक्षण", "unit": "kg", "price_min": 10, "price_max": 20, "price_date_bs": "2099-01-01", "source_note": "smoke test"})
        check("admin enters a price by hand", r.status_code == 200, r.text[:200])
        check("farmer cannot enter prices (403)", call("POST", "/api/admin/market-prices", farmer, json={"item_name_ne": "x", "unit": "kg", "price_min": 1, "price_max": 2, "price_date_bs": "2099-01-01"}).status_code == 403)

        # ---- one-time codes, forgot password, change number, remember me (PROPOSED)
        secret = get_settings().jwt_secret

        def find_code(purpose, target):
            """Only a hash of each code is stored, so the test finds the code by trying all 1,000,000 (about 2 seconds)."""
            doc = db.otps.find_one({"purpose": purpose, "target": target}, sort=[("created_at", -1)])
            for n in range(10 ** 6):
                code = f"{n:06d}"
                if otp.code_matches(code, doc["code_hash"], purpose, target, secret):
                    return code
            return None

        newp = phone()
        newt = "+977" + newp
        newe = email_address()

        def login_full(identifier, password, email, remember=False):
            """Password, then the emailed code if the server asks for one (only with LOGIN_EMAIL_CODE=true)."""
            for d in db.otps.find({"target": email}):  # skip the 60-second wait between codes (test only)
                db.otps.update_one({"_id": d["_id"]}, {"$set": {"created_at": d["created_at"] - timedelta(minutes=2)}})
            first = c.post("/api/auth/login", json={"identifier": identifier, "password": password, "remember": remember})
            if first.status_code != 200 or not first.json().get("two_step_required"):
                return first
            code = find_code("login", email)
            return c.post("/api/auth/login/verify", json={"challenge_token": first.json()["challenge_token"], "code": code, "remember": remember})

        r = c.post("/api/auth/otp/request", json={"purpose": "register", "identifier": newe})
        check("sign-up code requested (email)", r.status_code == 200 and r.json().get("sent_to", "").endswith("@example.test"), r.text)
        check("asking again at once is blocked (429)", c.post("/api/auth/otp/request", json={"purpose": "register", "identifier": newe}).status_code == 429)
        check("sign-up needs an email, not a phone (422)", c.post("/api/auth/otp/request", json={"purpose": "register", "identifier": newp}).status_code == 422)
        base = {"role": "farmer", "full_name": "Otp Farmer", "phone": newp, "email": newe, "password": PASSWORD}
        check("register without a code is rejected (422)", c.post("/api/auth/register", json=base).status_code == 422)
        check("register with a fake proof is rejected (400)", c.post("/api/auth/register", json={**base, "proof_token": "x" * 40}).status_code == 400)
        code = find_code("register", newe)
        wrong = "000000" if code != "000000" else "111111"
        r = c.post("/api/auth/otp/verify", json={"purpose": "register", "identifier": newe, "code": wrong})
        check("wrong code refused (400)", r.status_code == 400, r.text)
        r = c.post("/api/auth/otp/verify", json={"purpose": "register", "identifier": newe, "code": code})
        check("right code gives a proof token", r.status_code == 200 and "proof_token" in r.json(), r.text)
        proof = r.json()["proof_token"]
        check("the same code cannot be used twice (400)", c.post("/api/auth/otp/verify", json={"purpose": "register", "identifier": newe, "code": code}).status_code == 400)
        body = {**base, "proof_token": proof}
        check("a proof for another email is refused (400)", c.post("/api/auth/register", json={**body, "email": email_address()}).status_code == 400)
        r = c.post("/api/auth/register", json=body)
        check("register with the proof works (201)", r.status_code == 201 and r.json()["user"]["email"] == newe, r.text)
        newuser = {"id": r.json()["user"]["id"], "h": {"Authorization": "Bearer " + r.json()["access_token"]}}
        created_users.append(newuser["id"])
        check("the proof works only once (400)", c.post("/api/auth/register", json={**body, "phone": phone(), "email": email_address()}).status_code == 400)

        # forgot password: same answer for a number that does not exist; the code goes to the email on file
        r1 = c.post("/api/auth/otp/request", json={"purpose": "reset", "identifier": phone()})
        r2 = c.post("/api/auth/otp/request", json={"purpose": "reset", "identifier": newp})
        check("forgot-password answer is the same for unknown and known numbers", r1.status_code == r2.status_code == 200 and r1.json() == r2.json(), r2.text)
        code = find_code("reset", newe)
        r = c.post("/api/auth/otp/verify", json={"purpose": "reset", "identifier": newp, "code": code})
        check("reset code (sent to the email on file) accepted using the phone number", r.status_code == 200, r.text)
        r = c.post("/api/auth/password/reset", json={"proof_token": r.json()["proof_token"], "new_password": "NewPass#2026x"})
        check("password reset works", r.status_code == 200, r.text)
        check("old password no longer works (401)", c.post("/api/auth/login", json={"identifier": newp, "password": PASSWORD}).status_code == 401)
        r = login_full(newp, "NewPass#2026x", newe, remember=True)
        check("login with the new password works, remember token issued", r.status_code == 200 and r.json().get("remember_token"), r.text)
        rt = r.json()["remember_token"]
        newuser["h"] = {"Authorization": "Bearer " + r.json()["access_token"]}
        r = c.post("/api/auth/remember", json={"remember_token": rt})
        check("remember token gives a fresh login", r.status_code == 200 and r.json().get("remember_token") and r.json()["remember_token"] != rt, r.text)
        rt2 = r.json()["remember_token"]
        check("an used remember token stops working (401)", c.post("/api/auth/remember", json={"remember_token": rt}).status_code == 401)
        c.post("/api/auth/logout", json={"remember_token": rt2})
        check("after logout the remember token stops working (401)", c.post("/api/auth/remember", json={"remember_token": rt2}).status_code == 401)
        check("login without remember gives no token", login_full(newp, "NewPass#2026x", newe).json().get("remember_token") is None)

        # login: since 3 Dec 2026 the right password alone logs in (LOGIN_EMAIL_CODE off, the default);
        # with LOGIN_EMAIL_CODE=true the emailed code is still needed after the password.
        PW2 = "NewPass#2026x"
        for d in db.otps.find({"target": newe}):
            db.otps.update_one({"_id": d["_id"]}, {"$set": {"created_at": d["created_at"] - timedelta(minutes=2)}})
        before_codes = db.otps.count_documents({"purpose": "login", "target": newe})
        r = c.post("/api/auth/login", json={"identifier": newp, "password": PW2, "remember": True})
        if not get_settings().login_email_code:
            check("the right password alone logs in (no emailed code)", r.status_code == 200 and r.json().get("access_token") and not r.json().get("two_step_required"), r.text)
            check("no login code was emailed", db.otps.count_documents({"purpose": "login", "target": newe}) == before_codes)
            check("remember me still works with password-only login", bool(r.json().get("remember_token")), r.text)
            check("docs-page login works with the password", c.post("/api/auth/token", data={"username": newp, "password": PW2}).status_code == 200)
            check("a wrong password still does not log in (401)", c.post("/api/auth/login", json={"identifier": newp, "password": "wrong-pass"}).status_code == 401)
        else:
            check("password alone does not log in", r.status_code == 200 and r.json().get("two_step_required") is True and not r.json().get("access_token"), r.text)
            challenge = r.json()["challenge_token"]
            check("the login screen tells where the code went", (r.json().get("sent_to") or "").endswith("@example.test"))
            check("docs-page login is refused (403)", c.post("/api/auth/token", data={"username": newp, "password": PW2}).status_code == 403)
            code = find_code("login", newe)
            wrong = "000000" if code != "000000" else "111111"
            check("wrong login code refused (400)", c.post("/api/auth/login/verify", json={"challenge_token": challenge, "code": wrong}).status_code == 400)
            r = c.post("/api/auth/login/verify", json={"challenge_token": challenge, "code": code, "remember": True})
            check("right login code finishes the login", r.status_code == 200 and r.json().get("access_token") and r.json().get("remember_token"), r.text)
            check("the same challenge works only once (400)", c.post("/api/auth/login/verify", json={"challenge_token": challenge, "code": code}).status_code == 400)
        check("a sign-up proof cannot be used as a login challenge (400)", c.post("/api/auth/login/verify", json={"challenge_token": otp.create_proof("register", newe, secret), "code": "123456"}).status_code == 400)

        # change phone number: the code goes to the email on the account
        changed = phone()
        ct = "+977" + changed
        check("change-number needs login (401)", c.post("/api/me/phone/otp", json={"phone": changed}).status_code == 401)
        check("cannot change to a number already registered (409)", call("POST", "/api/me/phone/otp", newuser, json={"phone": farmer["phone"]}).status_code == 409)
        for d in db.otps.find({"target": newe}):
            db.otps.update_one({"_id": d["_id"]}, {"$set": {"created_at": d["created_at"] - timedelta(minutes=2)}})
        r = call("POST", "/api/me/phone/otp", newuser, json={"phone": changed})
        check("code sent to the account email", r.status_code == 200 and (r.json().get("sent_to") or "").endswith("@example.test"), r.text)
        code = find_code("change_phone", newe)
        r = call("POST", "/api/me/phone/verify", newuser, json={"phone": changed, "code": code})
        check("code accepted", r.status_code == 200, r.text)
        cproof = r.json()["proof_token"]
        check("wrong password blocks the change (403)", call("PUT", "/api/me/phone", newuser, json={"proof_token": cproof, "password": "wrong-password"}).status_code == 403)
        r = call("PUT", "/api/me/phone", newuser, json={"proof_token": cproof, "password": PW2})
        check("number changed", r.status_code == 200 and r.json()["phone"] == ct, r.text)
        check("login with the new number works", login_full(changed, PW2, newe).json().get("access_token") is not None)
        check("old number no longer logs in (401)", c.post("/api/auth/login", json={"identifier": newp, "password": PW2}).status_code == 401)
        check("a sign-up proof cannot be used to reset a password (400)", c.post("/api/auth/password/reset", json={"proof_token": otp.create_proof("register", newe, secret), "new_password": "Another#Pass1"}).status_code == 400)
        check("security headers present", c.get("/health").headers.get("x-content-type-options") == "nosniff")
    finally:
        ids = [ObjectId(i) for i in created_users]
        db.otps.delete_many({"target": {"$in": TEST_TARGETS}})
        db.remember_tokens.delete_many({"user_id": {"$in": ids}})
        order_ids = [o["_id"] for o in db.orders.find({"$or": [{"farmer_id": {"$in": ids}}, {"buyer_id": {"$in": ids}}]}, {"_id": 1})]
        db.ratings.delete_many({"order_id": {"$in": order_ids}})
        db.offers.delete_many({"$or": [{"farmer_id": {"$in": ids}}, {"buyer_id": {"$in": ids}}]})
        db.complaints.delete_many({"$or": [{"reporter_id": {"$in": ids}}, {"target_user_id": {"$in": ids}}]})
        db.payments.delete_many({"order_id": {"$in": order_ids}})
        db.order_messages.delete_many({"order_id": {"$in": order_ids}})
        db.calls.delete_many({"order_id": {"$in": order_ids}})
        db.orders.delete_many({"_id": {"$in": order_ids}})
        db.listing_photos.delete_many({"farmer_id": {"$in": ids}})
        db.profile_photos.delete_many({"_id": {"$in": ids}})
        db.listings.delete_many({"farmer_id": {"$in": ids}})
        db.shops.delete_many({"buyer_id": {"$in": ids}})
        db.crop_reports.delete_many({"farmer_id": {"$in": ids}})
        db.input_orders.delete_many({"farmer_id": {"$in": ids}})
        db.input_shops.delete_many({"name": {"$in": ["Smoke Agrovet", "Smoke Import Agrovet"]}})
        db.crop_practices.delete_many({"varieties": "Smoke test variety"})
        db.market_prices.delete_many({"price_date_bs": "2099-01-01"})
        db.guides.delete_many({"crop": "green_beans", "source": "Smoke test source 2026"})
        if guide_backup is not None:
            db.guides.replace_one({"crop": "green_beans"}, guide_backup, upsert=True)
        db.admin_activity.delete_many({"admin_id": {"$in": ids}})
        db.users.delete_many({"_id": {"$in": ids}})
        print("\nTemporary test data deleted.")
    print(f"\n{results['pass']} passed, {results['fail']} failed")
    sys.exit(1 if results["fail"] else 0)


if __name__ == "__main__":
    main()
