"""Tests for app/kalimati/parsing.py.

The HTML below is a TEST FIXTURE that imitates the home-page table as we saw it on
2083-08-03 BS (Nepali text, Devanagari digits, unit inside brackets). It is NOT a copy of
Kalimati's real HTML, which we have not inspected yet. Run the real-page check from the
README before trusting the collector.
"""
import pytest

from app.kalimati.parsing import (
    ParseError,
    crop_group_for,
    find_bs_date,
    make_item_key,
    parse_bulletin,
    parse_number,
    parse_unit,
    to_ascii_digits,
)

REAL_STYLE_ROWS = [
    ("गोलभेडा ठूलो(नेपाली) (के.जी.)", "रू ६०", "रू ७०", "रू ६५.००"),
    ("गोलभेडा सानो(टनेल) (के जी)", "रू ३०", "रू ५०", "रू ४१.००"),
    ("आलु रातो(लाम्चो) (के.जी.)", "रू ४५", "रू ५०", "रू ४७.५०"),
    ("रातो आलु(गोलो) (के जी)", "रू ४५", "रू ५०", "रू ४७.५०"),
    ("बन्दा(लोकल) (के.जी.)", "रू २०", "रू ३०", "रू २५.००"),
    ("रातो बन्दा (के.जी.)", "रू १५०", "रू १८०", "रू १६५.००"),
    ("काउली स्थानिय (के.जी.)", "रू २५", "रू ३५", "रू ३०.००"),
    ("घिउ सिमी(लोकल) (के.जी.)", "रू ८०", "रू ९०", "रू ८५.००"),
    ("पार्सले (के.जी.)", "रू २४००", "रू २८००", "रू २,६००.००"),
    ("केरा(नेपाली) (दर्जन)", "रू १००", "रू १५०", "रू १२५.००"),
    ("भुई कटहर (प्रति गोटा)", "रू १५०", "रू २००", "रू १७५.००"),
]
FILLER = [(f"परीक्षण वस्तु {i} (के.जी.)", "रू १०", "रू २०", "रू १५.००") for i in range(30)]


def make_html(rows, date="संकलित दैनिक थोक मूल्य - वि.सं. मङ्सिर ०३, २०८३"):
    body = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows
    )
    return (
        f"<html><head><style>.x{{}}</style></head><body><h5>{date}</h5>"
        "<table><tr><th>कृषि उपज</th><th>न्यूनतम</th><th>अधिकतम</th><th>औसत</th></tr>"
        f"{body}</table><script>var a=1;</script></body></html>"
    )


def test_devanagari_digits():
    assert to_ascii_digits("६५.५०") == "65.50"


def test_parse_number():
    assert parse_number("रू ६५.००") == 65.0
    assert parse_number("रू २,६००.००") == 2600.0
    assert parse_number("") is None
    assert parse_number("abc") is None


@pytest.mark.parametrize(
    "text,expected",
    [("के.जी.", "kg"), ("केजी", "kg"), ("के जी", "kg"), ("दर्जन", "dozen"),
     ("प्रति गोटा", "piece"), ("लिटर", None)],
)
def test_parse_unit(text, expected):
    assert parse_unit(text) == expected


def test_find_bs_date():
    assert find_bs_date("वि.सं. मङ्सिर ०३, २०८३") == "2083-08-03"
    assert find_bs_date("वि.सं. मंसिर 3, 2083") == "2083-08-03"
    assert find_bs_date("no date here") is None


def test_crop_groups():
    assert crop_group_for("गोलभेडा ठूलो(नेपाली)") == "tomato"
    assert crop_group_for("रातो आलु(गोलो)") == "potato"
    assert crop_group_for("आलु सेतो") == "potato"
    assert crop_group_for("काउली स्थानिय") == "cauliflower"
    assert crop_group_for("बन्दा(लोकल)") == "cabbage"
    assert crop_group_for("रातो बन्दा") is None  # red cabbage is not the cabbage crop
    assert crop_group_for("स्थानीय काउली(ज्यापु)") == "cauliflower"
    assert crop_group_for("ब्रोकाउली") is None  # broccoli is not cauliflower
    # Green beans (decided 25 Nov 2026): fresh green beans only.
    assert crop_group_for("घिउ सिमी(लोकल)") == "green_beans"
    assert crop_group_for("घिउ सिमी (हाइब्रीड)") == "green_beans"
    assert crop_group_for("घिउ सिमी(राजमा)") is None
    assert crop_group_for("टाटे सिमी") is None


def test_item_key_removes_spaces():
    assert make_item_key("काउली  स्थानिय") == "काउलीस्थानिय"


def test_parse_full_bulletin():
    b = parse_bulletin(make_html(REAL_STYLE_ROWS + FILLER))
    assert b.price_date_bs == "2083-08-03"
    assert len(b.rows) == len(REAL_STYLE_ROWS) + len(FILLER)
    first = b.rows[0]
    assert (first.name_ne, first.unit) == ("गोलभेडा ठूलो(नेपाली)", "kg")
    assert (first.price_min, first.price_max, first.price_avg) == (60.0, 70.0, 65.0)
    by_name = {r.name_ne: r for r in b.rows}
    assert by_name["पार्सले"].price_avg == 2600.0
    assert by_name["केरा(नेपाली)"].unit == "dozen"
    assert by_name["भुई कटहर"].unit == "piece"


def test_bad_row_is_skipped_with_warning():
    rows = REAL_STYLE_ROWS + FILLER + [("खराब वस्तु (के.जी.)", "रू ९०", "रू ५०", "रू ७०.००")]
    b = parse_bulletin(make_html(rows))
    assert all(r.name_ne != "खराब वस्तु" for r in b.rows)
    assert any("price range looks wrong" in w for w in b.warnings)


def test_duplicate_rows_kept_once():
    b = parse_bulletin(make_html(REAL_STYLE_ROWS + REAL_STYLE_ROWS + FILLER))
    assert len(b.rows) == len(REAL_STYLE_ROWS) + len(FILLER)


def test_five_column_price_page_layout():
    html = (
        "<html><body>वि.सं. मङ्सिर ०३, २०८३<table>"
        "<tr><th>कृषि उपज</th><th>ईकाइ</th><th>न्यूनतम</th><th>अधिकतम</th><th>औसत</th></tr>"
        + "".join(
            f"<tr><td>वस्तु {i}</td><td>के.जी.</td><td>१०</td><td>२०</td><td>१५</td></tr>"
            for i in range(35)
        )
        + "</table></body></html>"
    )
    b = parse_bulletin(html)
    assert len(b.rows) == 35 and b.rows[0].unit == "kg"


def test_empty_table_raises():
    """The /price page showed an empty table (prices loaded later by the page)."""
    html = "<html><body>वि.सं. मङ्सिर ०३, २०८३<table><tr><th>कृषि उपज</th></tr></table></body></html>"
    with pytest.raises(ParseError):
        parse_bulletin(html)


def test_missing_date_raises():
    with pytest.raises(ParseError):
        parse_bulletin(make_html(REAL_STYLE_ROWS + FILLER, date="no date"))
