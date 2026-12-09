"""The admin activity log names the user / order an action was about (found missing in the 24 Nov 2026 browser test)."""
import pytest

pytest.importorskip("fastapi")

from bson import ObjectId  # noqa: E402

from app.routers.admin import _target_labels  # noqa: E402


class Coll:
    def __init__(self, docs):
        self.docs = docs

    def find(self, query, projection=None):
        wanted = {str(x) for x in query["_id"]["$in"]}
        return [d for d in self.docs if str(d["_id"]) in wanted]


class Db:
    def __init__(self, users=(), orders=(), payments=()):
        self.users, self.orders, self.payments = Coll(list(users)), Coll(list(orders)), Coll(list(payments))


def test_user_order_and_payment_get_readable_labels():
    sita, order, pay = ObjectId(), ObjectId(), ObjectId()
    db = Db(
        users=[{"_id": sita, "full_name": "Sita Rai", "phone": "+9779800000000"}],
        orders=[{"_id": order, "code": "KS1043"}],
        payments=[{"_id": pay, "order_id": order}],
    )
    docs = [
        {"target_type": "user", "target_id": sita},
        {"target_type": "order", "target_id": order},
        {"target_type": "payment", "target_id": pay},
        {"target_type": "guide", "target_id": "tomato"},
    ]
    labels = _target_labels(db, docs)
    assert labels[("user", str(sita))] == "Sita Rai (+9779800000000)"
    assert labels[("order", str(order))] == "KS1043"
    assert labels[("payment", str(pay))] == "KS1043"
    assert ("guide", "tomato") not in labels  # other kinds keep their detail text instead


def test_deleted_user_has_no_label():
    gone = ObjectId()
    assert _target_labels(Db(), [{"target_type": "user", "target_id": gone}]) == {}
