"""Crop practices read from the verified CSV (25 Nov 2026)."""
from pathlib import Path

import pytest

from app.practice_rules import amounts_for_area, fits_zone, parse_range, read_csv, row_to_practice, RowError, to_ropani

DATA = Path(__file__).resolve().parents[2] / "5_data_and_sources" / "guidance" / "koshi_krishi_diary_2083_vegetables.csv"


def test_ranges_as_printed():
    assert parse_range("1500-2000") == (1500, 2000)
    assert parse_range("8-10") == (8, 10)
    assert parse_range("7") == (7, 7)
    assert parse_range("१५००-") == (1500, 1500)
    assert parse_range("") is None and parse_range("-") is None


def test_the_diary_file_reads_without_errors():
    practices, errors = read_csv(DATA.read_text(encoding="utf-8"))
    assert errors == []
    assert {p["crop"] for p in practices} == {"tomato", "potato", "cauliflower", "cabbage", "green_beans"}
    assert all(p["page"] and p["source"] for p in practices)
    # Every planting time printed in the book is understood as months.
    for p in practices:
        for zone, text in p["timing"].items():
            if text:
                assert p["months"][zone], (p["varieties"], zone, text)


def test_a_row_is_kept_exactly():
    practices, _ = read_csv(DATA.read_text(encoding="utf-8"))
    roma = next(p for p in practices if p["varieties"] == "रोमा")
    assert roma["page"] == 164
    assert roma["per_ropani"]["compost"] == {"text": "1500-2000", "min": 1500, "max": 2000}
    assert roma["per_ropani"]["urea"]["min"] == 8 and roma["per_ropani"]["dap"]["min"] == 7
    assert roma["seed"]["min"] == 7 and roma["seed"]["max"] == 10 and roma["seed"]["unit"] == "g"
    assert roma["months"]["mid_hills"] == [5, 11] and fits_zone(roma, "high_hills")
    beans = next(p for p in practices if p["varieties"] == "त्रिशुली")
    assert beans["per_ropani"]["urea"]["min"] is None          # the book has no urea for beans
    assert not fits_zone(beans, "terai")                         # no Terai time printed


def test_bad_rows_are_refused():
    base = {"crop": "tomato", "varieties": "x", "source": "s", "page": "1"}
    for bad, why in [({"crop": "maize"}, "Unknown crop"), ({"page": ""}, "required"), ({"seed_min": "5"}, "seed_unit"),
                     ({"seed_unit": "lb", "seed_min": "1"}, "g or kg"), ({"urea": ""}, None)]:
        row = {**base, **bad}
        if why is None:
            assert row_to_practice(row)["per_ropani"]["urea"]["min"] is None
        else:
            with pytest.raises(RowError, match=why):
                row_to_practice(row)
    good, errors = read_csv("crop,varieties,source,page\ntomato,a,s,1\nmaize,b,s,2\n")
    assert len(good) == 1 and errors[0]["line"] == 3


def test_amounts_scale_with_the_area():
    practices, _ = read_csv(DATA.read_text(encoding="utf-8"))
    roma = next(p for p in practices if p["varieties"] == "रोमा")
    a = amounts_for_area(roma, 2)
    assert a["fertilizer_kg"]["compost"] == {"min": 3000, "max": 4000}
    assert a["fertilizer_kg"]["urea"] == {"min": 16, "max": 16}
    assert a["seed"] == {"min": 14, "max": 20, "unit": "g"}
    assert to_ropani(16, "aana") == pytest.approx(1, rel=1e-3)
    assert to_ropani(1, "bigha") == pytest.approx(13.31, rel=1e-3)
    with pytest.raises(ValueError):
        to_ropani(0, "ropani")
