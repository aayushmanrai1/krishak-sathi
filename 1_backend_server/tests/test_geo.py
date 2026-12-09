import pytest
from pydantic import ValidationError

from app.geo import bounding_box, haversine_km
from app.shop_schemas import ShopIn


def test_zero_distance():
    assert haversine_km(26.91, 87.93, 26.91, 87.93) == 0


def test_known_distance():
    # Kathmandu (27.7172, 85.3240) to Pokhara (28.2096, 83.9856) is roughly 142 km in a straight line
    assert 138 < haversine_km(27.7172, 85.3240, 28.2096, 83.9856) < 146


def test_one_degree_latitude_is_about_111_km():
    assert 110.5 < haversine_km(26.0, 87.0, 27.0, 87.0) < 111.8


def test_bounding_box_contains_circle():
    lat, lng = 26.91, 87.93
    a, b, c, d = bounding_box(lat, lng, 10)
    assert a < lat < b and c < lng < d
    # a point 9 km north must be inside the box
    assert a <= lat + 9 / 111 <= b


def test_shop_ok_and_bad():
    s = ShopIn(shop_name="  Rai  Mart ", district="Ilam", latitude=26.91, longitude=87.93)
    assert s.shop_name == "Rai Mart"
    for over in (dict(shop_name="R"), dict(district=""), dict(latitude=26.9), dict(latitude=51.5, longitude=-0.1)):
        data = dict(shop_name="Rai Mart", district="Ilam")
        data.update(over)
        with pytest.raises(ValidationError):
            ShopIn(**data)
