"""Exact money and quantity arithmetic. Standard library only.

Computers store decimals like 0.1 inexactly. To keep money and stock exact, the database keeps:
  * quantities as whole 'hundredths' of a unit   (12.5 kg  -> 1250)
  * money as whole 'paisa'                       (Rs 60.50 -> 6050)
Both use the same two-decimal conversion below.
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


def has_max_two_decimals(value) -> bool:
    try:
        scaled = Decimal(str(value)) * 100
    except InvalidOperation:
        return False
    return scaled == scaled.to_integral_value()


def to_hundredths(value) -> int:
    """12.5 -> 1250,  60 -> 6000,  0.01 -> 1."""
    return int((Decimal(str(value)) * 100).to_integral_value(ROUND_HALF_UP))


def from_hundredths(cents: int) -> float:
    """1250 -> 12.5"""
    return round(cents / 100, 2)


def amount_paisa(quantity_hundredths: int, price_paisa: int) -> int:
    """Total price in paisa for a quantity (in hundredths of a unit) at a price per unit (paisa).

    40 kg at Rs 60:  amount_paisa(4000, 6000) = 240000 paisa = Rs 2,400. Rounds half up.
    """
    return (quantity_hundredths * price_paisa + 50) // 100
