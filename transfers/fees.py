from decimal import ROUND_HALF_UP, Decimal

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
CENT = Decimal("0.01")


def calculate_fee(amount: Decimal) -> Decimal:
    """Return the fee for a USD amount: 3%, at least 2.00, rounded half-up to the cent."""
    # bool is a subclass of int, and floats cannot represent cents exactly, so reject both.
    if isinstance(amount, bool) or not isinstance(amount, (Decimal, int)):
        raise TypeError("amount must be a Decimal")
    if amount <= 0:
        raise ValueError("amount must be positive")

    fee = (Decimal(amount) * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)
