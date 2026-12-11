from decimal import Decimal

import pytest

from transfers.fees import calculate_fee


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("66.66", "2.00"),  # 1.9998 is below the minimum
        ("66.84", "2.01"),  # 2.0052 rounds up
        ("101.50", "3.05"),  # 3.045 rounds half-up, not to even
        ("10.00", "2.00"),
        ("1000.00", "30.00"),
    ],
)
def test_fee(amount, expected):
    fee = calculate_fee(Decimal(amount))
    assert fee == Decimal(expected)
    assert fee.as_tuple().exponent == -2


def test_float_is_rejected():
    with pytest.raises(TypeError):
        calculate_fee(100.0)


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-5.00")])
def test_non_positive_is_rejected(amount):
    with pytest.raises(ValueError):
        calculate_fee(amount)
