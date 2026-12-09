"""English item names from Kalimati's own English page (app/kalimati/english_names.py). No internet: the pages below are
test fixtures in the shape of Kalimati's table; the English names are the ones Kalimati's English page used on 3 Dec 2026."""
from datetime import datetime, timedelta, timezone

import pytest

from app.kalimati import agent
from app.kalimati import english_names as en
from app.prices_store import save_price
from app.routers.prices import latest_prices
from tests.fake_mongo import FakeDb
from tests.test_parsing import make_html
from tests.test_price_agent import at, never, no_pause, page

ROWS = [  # (Nepali label, English label, min, max, avg)
    ("गोलभेडा ठूलो(नेपाली)", "Tomato Big(Nepali)", "६०", "७०", "६५.००"),
    ("गोलभेडा सानो(लोकल)", "Tomato Small(Local)", "१५", "२५", "१९.१७"),
    ("काउली स्थानिय", "Cauli Local", "२५", "३५", "३०.००"),
    ("केरा(नेपाली)", "Banana(Nepali)", "१००", "१५०", "१२५.००"),
]
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def nepali_page(rows=ROWS):
    return make_html([(f"{ne} (के.जी.)", f"रू {lo}", f"रू {hi}", f"रू {av}") for ne, _, lo, hi, av in rows])


def english_page(rows=ROWS):
    return make_html(
        [(f"{e} (KG)", f"Rs {lo.translate(DIGITS)}", f"Rs {hi.translate(DIGITS)}", f"Rs {av.translate(DIGITS)}") for _, e, lo, hi, av in rows],
        date="Daily Wholesale Price",
    )


def test_names_are_paired_row_by_row_and_checked_by_price():
    pairs, problems = en.pair_names(nepali_page(), english_page())
    assert problems == []
    assert {p["item_key"]: p["item_name_en"] for p in pairs} == {
        "गोलभेडाठूलो(नेपाली)": "Tomato Big(Nepali)",
        "गोलभेडासानो(लोकल)": "Tomato Small(Local)",
        "काउलीस्थानिय": "Cauli Local",
        "केरा(नेपाली)": "Banana(Nepali)",
    }


def test_a_row_whose_prices_differ_gets_no_name():
    shifted = list(ROWS)
    shifted[1] = ("गोलभेडा सानो(लोकल)", "Tomato Small(Local)", "१६", "२५", "१९.१७")  # English page shows another price
    pairs, problems = en.pair_names(nepali_page(), english_page(shifted))
    assert "गोलभेडासानो(लोकल)" not in {p["item_key"] for p in pairs} and len(problems) == 1


def test_pages_that_are_not_the_same_list_save_nothing():
    with pytest.raises(en.NamePairingError):
        en.pair_names(nepali_page(), english_page(ROWS[:3]))  # one row missing: every row after it would be wrong
    with pytest.raises(en.NamePairingError):
        en.pair_names(nepali_page(), english_page(ROWS[::-1]))  # same items, other order: every row disagrees


def test_names_file_keeps_old_names_and_is_read_back(tmp_path):
    path = tmp_path / "names.csv"
    now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
    pairs, _ = en.pair_names(nepali_page(), english_page())
    assert en.save_names(pairs, "2083-08-17", now, path) == 4
    assert en.save_names(pairs[:1], "2083-08-18", now, path) == 0  # same name again: nothing changed, others kept
    assert en.english_name("केरा(नेपाली)", path) == "Banana(Nepali)"
    assert en.english_name("नभएको", path) is None
    assert en.last_checked(path) == now


def test_price_answers_carry_the_english_name(tmp_path, monkeypatch):
    path = tmp_path / "names.csv"
    pairs, _ = en.pair_names(nepali_page(), english_page())
    en.save_names(pairs, "2083-08-17", datetime.now(timezone.utc), path)
    monkeypatch.setattr(en, "NAMES_CSV", path)
    monkeypatch.setattr(en.english_name, "__defaults__", (path,))
    db = FakeDb()
    save_price(db, name_ne="काउली स्थानिय", unit="kg", price_min=25, price_max=35, price_avg=30, price_date_bs="2083-08-17", source="kalimati_auto")
    save_price(db, name_ne="नयाँ तरकारी", unit="kg", price_min=10, price_max=20, price_avg=15, price_date_bs="2083-08-17", source="kalimati_auto")
    names = {i.item_name_ne: i.item_name_en for i in latest_prices(crop=None, db=db).items}
    assert names == {"काउली स्थानिय": "Cauli Local", "नयाँ तरकारी": None}  # unknown item: the app shows the Nepali name


# ---------------------------------------------------------------- the agent refreshes names by itself, carefully

def test_agent_fetches_english_names_once_when_an_item_has_none(tmp_path):
    path = tmp_path / "names.csv"
    db = FakeDb()
    asked, pauses = [], []

    def english():
        asked.append(1)
        return english_page_for_agent()

    agent.check_once(db, at(3, 9), lambda: page(17), never, "u", lambda: pauses.append(1), english, path)
    assert len(asked) == 1 and len(pauses) == 1  # one extra request, after the polite pause
    assert en.english_name("गोलभेडाठूलो(नेपाली)", path) == "Tomato Big(Nepali)"
    names_run = [r for r in db.price_agent_runs.docs if r["kind"] == "english_names"]
    assert names_run[0]["outcome"] == "names_saved"
    # all names known now: the next visit asks for nothing extra
    agent.check_once(db, at(3, 15), lambda: page(17), never, "u", no_pause, english, path)
    assert len(asked) == 1


def test_agent_tries_english_names_at_most_once_a_day_even_when_it_fails(tmp_path):
    path = tmp_path / "names.csv"
    db = FakeDb()
    asked = []

    def broken():
        asked.append(1)
        raise OSError("no internet")

    agent.check_once(db, at(3, 9), lambda: page(17), never, "u", no_pause, broken, path)
    agent.check_once(db, at(3, 15), lambda: page(17), never, "u", no_pause, broken, path)
    assert len(asked) == 1  # not again within 24 hours
    assert db.market_prices.count_documents({"price_date_bs": "2083-08-17"}) == 41  # prices saved all the same
    agent.check_once(db, at(4, 9, 30), lambda: page(18), never, "u", no_pause, broken, path)
    assert len(asked) == 2


def english_page_for_agent():
    """The English twin of test_price_agent.page(): same rows (REAL_STYLE_ROWS + FILLER) and prices, English labels."""
    from tests.test_parsing import FILLER, REAL_STYLE_ROWS

    english = ["Tomato Big(Nepali)", "Tomato Small(Tunnel)", "Potato Red(Long)", "Potato Red(Round)", "Cabbage(Local)",
               "Cabbage(Red)", "Cauli Local", "French Bean(Local)", "Parsley", "Banana(Nepali)", "Jack Fruit"]
    rows = []
    for (label, mn, mx, av), name in zip(REAL_STYLE_ROWS + FILLER, english + [f"Test item {i}" for i in range(len(FILLER))]):
        unit = label[label.rindex("(") + 1:-1]
        rows.append((f"{name} ({'KG' if 'जी' in unit else unit})", mn.replace("रू", "Rs"), mx.replace("रू", "Rs"), av.replace("रू", "Rs")))
    return make_html(rows, date="Daily Wholesale Price")


def test_refresh_needed_only_for_unknown_items_and_not_twice_a_day(tmp_path):
    path = tmp_path / "names.csv"
    now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
    pairs, _ = en.pair_names(nepali_page(), english_page())
    en.save_names(pairs, "2083-08-17", now, path)
    assert not en.needs_refresh(["काउलीस्थानिय"], now + timedelta(days=3), path)
    assert not en.needs_refresh(["नयाँ"], now + timedelta(hours=5), path)
    assert en.needs_refresh(["नयाँ"], now + timedelta(hours=25), path)
