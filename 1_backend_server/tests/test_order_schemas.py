from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.order_schemas import DeliverIn, DisputeIn, OrderCreate, PaymentCreate, RatingIn, RequiredReasonIn, ResolveIn

LID = "a" * 24
SOON = (date.today() + timedelta(days=2)).isoformat()


def test_order_ok():
    o = OrderCreate(listing_id=LID, quantity=40, needed_by=SOON, note="  morning  ")
    assert o.note == "morning" and o.quantity == 40


@pytest.mark.parametrize(
    "over",
    [dict(quantity=0), dict(quantity=-1), dict(quantity=1.234), dict(listing_id="short"), dict(needed_by="2020-01-01"), dict(needed_by="soon")],
)
def test_order_rejects_bad(over):
    data = dict(listing_id=LID, quantity=5)
    data.update(over)
    with pytest.raises(ValidationError):
        OrderCreate(**data)


def test_payment_ok_and_bad():
    assert PaymentCreate(amount=1000.5, method="cash").paid_on is None
    for over in (dict(amount=0), dict(amount=10.001), dict(method="bitcoin"), dict(paid_on="2999-01-01")):
        data = dict(amount=100, method="cash")
        data.update(over)
        with pytest.raises(ValidationError):
            PaymentCreate(**data)


def test_rating_range():
    assert RatingIn(stars=5).stars == 5
    for bad in (0, 6):
        with pytest.raises(ValidationError):
            RatingIn(stars=bad)


def test_required_text():
    with pytest.raises(ValidationError):
        DisputeIn(note="  ")
    with pytest.raises(ValidationError):
        RequiredReasonIn(reason="x")
    with pytest.raises(ValidationError):
        ResolveIn(note="ok ok", quantity=1.999)
    assert DeliverIn(quantity=39.5, handover_code="123456").quantity == 39.5
