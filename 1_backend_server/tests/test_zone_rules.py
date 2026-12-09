"""Zones and Nepali months (zone-based Guide, 25 Nov 2026)."""
from datetime import date

from app.zone_rules import approx_bs_month, decide_zone, month_span, parse_months, zone_for_altitude


def test_zone_from_height_uses_the_limits():
    assert zone_for_altitude(136) == "terai"
    assert zone_for_altitude(799) == "terai"
    assert zone_for_altitude(800) == "mid_hills"
    assert zone_for_altitude(1232) == "mid_hills"
    assert zone_for_altitude(1800) == "high_hills"
    assert zone_for_altitude(900, terai_max_m=1000) == "terai"


def test_choice_beats_height_beats_district():
    assert decide_zone("high_hills", 300, "Jhapa") == ("high_hills", "farmer")
    assert decide_zone(None, 1400, "Jhapa") == ("mid_hills", "altitude")
    assert decide_zone(None, None, " Jhapa ") == ("terai", "district")
    assert decide_zone(None, None, "Ilam") == ("mid_hills", "district")
    assert decide_zone(None, None, "Kathmandu") == (None, None)
    assert decide_zone("moon", None, None) == (None, None)


def test_month_ranges_go_round_the_year():
    assert month_span(11, 1) == [11, 12, 1]
    assert month_span(5, 5) == [5]


def test_months_as_printed_in_the_diary():
    assert parse_months("फागुन-चैत") == [11, 12]
    assert parse_months("फागुन/भदौ") == [5, 11]                     # two separate seasons
    assert parse_months("माघ-फागुन/साउन-भदौ") == [4, 5, 10, 11]
    assert parse_months("असार/श्रावण फागुन/चैत्र") == [3, 4, 11, 12]
    assert parse_months("मध्य साउन-भदौ") == [4, 5]
    assert parse_months("माघ-चैत्र (बर्खे) असोज-कार्तिक (हिउदे)") == [6, 7, 10, 11, 12]
    assert parse_months("भदौ-असोज/असोज-कात्तिक") == [5, 6, 7]
    assert parse_months("फागुन-") == [11]                           # end month missing in print
    assert parse_months("पुष-माघ÷ असोज-मंसिर") == [6, 7, 8, 9, 10]
    assert parse_months("---") == [] and parse_months(None) == []


def test_nepali_month_of_a_date():
    assert approx_bs_month(date(2026, 11, 25)) == 8   # Mangsir (Kalimati showed 2083-08-09 that day)
    assert approx_bs_month(date(2026, 4, 20)) == 1    # Baisakh
    assert approx_bs_month(date(2027, 1, 20)) == 10   # Magh
    assert approx_bs_month(date(2026, 3, 1)) == 11    # Falgun
