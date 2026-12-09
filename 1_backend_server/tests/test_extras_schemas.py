import pytest
from pydantic import ValidationError

from app.extras_schemas import CropReportIn, CropReportStatusIn, GuideIn, InputShopIn


def test_report_ok_and_trims():
    r = CropReportIn(crop="tomato", symptoms="  yellow   leaves  ", duration="days_3_7")
    assert r.symptoms == "yellow leaves"


@pytest.mark.parametrize("bad", [dict(crop="mango", symptoms="spots", duration="days_1_2"),
                                 dict(crop="tomato", symptoms="  ", duration="days_1_2"),
                                 dict(crop="tomato", symptoms="spots", duration="forever")])
def test_report_rejects_bad(bad):
    with pytest.raises(ValidationError):
        CropReportIn(**bad)


def test_report_status_needs_note_and_valid_status():
    assert CropReportStatusIn(status="referred", note="sent to officer").status == "referred"
    with pytest.raises(ValidationError):
        CropReportStatusIn(status="new", note="abc")
    with pytest.raises(ValidationError):
        CropReportStatusIn(status="reviewed", note="  ")


def test_guide_needs_source_and_content():
    with pytest.raises(ValidationError):
        GuideIn(source="x")  # too short and no content
    with pytest.raises(ValidationError):
        GuideIn(source="Agriculture office 2026", seed_per_ropani=5)  # unit missing
    g = GuideIn(source="Agriculture office 2026", fertilizer="as per soil test", seed_per_ropani=5, seed_unit="g")
    assert g.published is False


def test_input_shop_phone_and_coordinates():
    s = InputShopIn(name="Local Agrovet", district="Ilam", products="seeds, compost", phone="98-12345678")
    assert s.phone == "+9779812345678"
    with pytest.raises(ValidationError):
        InputShopIn(name="Local Agrovet", district="Ilam", products="seeds", phone="123")
    with pytest.raises(ValidationError):
        InputShopIn(name="Local Agrovet", district="Ilam", products="seeds", latitude=10.0, longitude=87.9)
