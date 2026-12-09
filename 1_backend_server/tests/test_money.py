import pytest

from app.money import amount_paisa, from_hundredths, has_max_two_decimals, to_hundredths


def test_to_and_from_hundredths():
    assert to_hundredths(12.5) == 1250
    assert to_hundredths(60) == 6000
    assert to_hundredths(0.01) == 1
    assert to_hundredths(0.1 + 0.2) == 30  # the classic float trap
    assert from_hundredths(1250) == 12.5


@pytest.mark.parametrize("value,ok", [(1, True), (1.5, True), (1.25, True), (0.1 + 0.2, False), (1.234, False), (60.555, False)])
def test_two_decimals(value, ok):
    # 0.1 + 0.2 is 0.30000000000000004 as text, so it is (correctly) not a clean 2-decimal number
    assert has_max_two_decimals(value) is ok


def test_amount_paisa():
    assert amount_paisa(4000, 6000) == 240000  # 40 kg at Rs 60 = Rs 2,400
    assert amount_paisa(1, 6000) == 60  # 0.01 kg at Rs 60 = 60 paisa
    assert amount_paisa(250, 3333) == 8333  # 2.5 x 33.33 = 83.325 -> rounds half up to 83.33
    assert amount_paisa(100, 1) == 1


def test_amount_is_never_float():
    assert isinstance(amount_paisa(1234, 5678), int)
