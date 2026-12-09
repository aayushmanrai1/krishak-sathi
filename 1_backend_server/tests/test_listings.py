from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.listing_rules import (
    approximate,
    can_transition,
    district_at,
    pilot_district,
    pilot_outlines,
    remaining,
    validate_coordinates,
    validate_ready_date,
)
from app.listing_schemas import ListingCreate, ListingUpdate

TODAY = date(2026, 11, 20)


def test_status_transitions():
    assert can_transition("draft", "active")
    assert can_transition("active", "paused")
    assert can_transition("paused", "active")
    assert can_transition("active", "closed")
    assert not can_transition("closed", "active")  # closed is final
    assert not can_transition("draft", "paused")
    assert not can_transition("active", "draft")
    assert not can_transition("active", "active")


def test_remaining_never_negative():
    assert remaining(5000, 2000) == 3000
    assert remaining(5000, 5000) == 0
    assert remaining(5000, 6000) == 0
    assert remaining(5000, 2000, 1000) == 2000  # sold stock is not available either


def test_approximate_rounds_to_two_decimals():
    assert approximate(26.912345, 87.934567) == (26.91, 87.93)


@pytest.mark.parametrize("value", ["2026-11-20", "2026-11-19", "2027-01-01", "2027-11-20"])
def test_good_dates(value):
    assert validate_ready_date(value, TODAY) == value


@pytest.mark.parametrize("value", ["", "18 November", "2026-13-01", "2026-02-30", "2026-11-18", "2027-11-22"])
def test_bad_dates(value):
    with pytest.raises(ValueError):
        validate_ready_date(value, TODAY)


def test_coordinates():
    validate_coordinates(None, None)
    validate_coordinates(26.91, 87.93)  # Ilam area
    with pytest.raises(ValueError):
        validate_coordinates(26.91, None)
    with pytest.raises(ValueError):
        validate_coordinates(51.5, -0.12)  # London
    validate_coordinates(26.64, 87.99)  # Birtamod, Jhapa
    with pytest.raises(ValueError, match="Ilam and Jhapa"):
        validate_coordinates(27.7172, 85.3240)  # Kathmandu: Nepal, but outside the pilot area


def test_district_outlines_are_loaded():
    assert [d for d, _ in pilot_outlines()] == ["Ilam", "Jhapa"]


@pytest.mark.parametrize("lat,lng,district", [
    (26.91, 87.93, "Ilam"), (26.8952, 88.0662, "Ilam"), (27.01, 87.93, "Ilam"),  # Ilam bazaar, Fikkal, Mai Pokhari
    (26.64, 87.99, "Jhapa"), (26.65, 88.16, "Jhapa"), (26.54, 88.09, "Jhapa"),  # Birtamod, Kakarbhitta, Bhadrapur
    (27.03958, 88.17746, None), (26.887, 88.187, None),  # just across the border in India (inside the box)
    (27.15, 87.76, None), (26.66, 87.62, None), (27.7, 85.3, None),  # Panchthar, Morang, Kathmandu
])
def test_district_at(lat, lng, district):
    assert district_at(lat, lng) == district


@pytest.mark.parametrize("raw,clean", [("Ilam", "Ilam"), (" ilam ", "Ilam"), ("JHAPA", "Jhapa"), ("Jhapa District", "Jhapa"),
                                       ("इलाम", "Ilam"), ("झापा", "Jhapa"), (None, None)])
def test_pilot_districts(raw, clean):
    assert pilot_district(raw) == clean


@pytest.mark.parametrize("raw", ["Kaski", "Kathmandu", "Panchthar", "I"])
def test_other_districts_are_refused(raw):
    with pytest.raises(ValueError, match="Ilam and Jhapa"):
        pilot_district(raw)


def good(**over):
    data = dict(
        crop="tomato", quantity=50, unit="kg", price_per_unit=60,
        ready_date=(date.today() + timedelta(days=3)).isoformat(), district=" Ilam ",
    )
    data.update(over)
    return data


def test_create_ok_and_cleaned():
    c = ListingCreate(**good(municipality="  Ilam   Municipality ", notes=" fresh "))
    assert c.district == "Ilam" and c.municipality == "Ilam Municipality" and c.notes == "fresh"
    assert c.publish is False and c.share_exact_location is False


@pytest.mark.parametrize(
    "over",
    [dict(crop="mango"), dict(quantity=0), dict(quantity=-5), dict(price_per_unit=0), dict(quantity=1.234), dict(price_per_unit=60.555), dict(unit="tonne"),
     dict(ready_date="2020-01-01"), dict(district="I"), dict(ward=0), dict(ward=99),
     dict(latitude=26.9), dict(latitude=60, longitude=100)],
)
def test_create_rejects_bad_input(over):
    with pytest.raises(ValidationError):
        ListingCreate(**good(**over))


def test_green_beans_is_an_allowed_crop():
    assert ListingCreate(**good(crop="green_beans")).crop == "green_beans"


def test_update_needs_at_least_one_field():
    with pytest.raises(ValidationError):
        ListingUpdate()


def test_update_partial_ok():
    u = ListingUpdate(price_per_unit=55)
    assert u.model_dump(exclude_unset=True) == {"price_per_unit": 55}


def test_update_cannot_blank_required_field():
    with pytest.raises(ValidationError):
        ListingUpdate(quantity=None)


def test_update_one_coordinate_alone_rejected():
    with pytest.raises(ValidationError):
        ListingUpdate(latitude=26.9)
