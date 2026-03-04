from decimal import Decimal

from app.services.split_service import _split_amount


def test_split_amount_equal() -> None:
    result = _split_amount(Decimal("12.00"), 3)
    assert result == [Decimal("4.00"), Decimal("4.00"), Decimal("4.00")]


def test_split_amount_remainder() -> None:
    result = _split_amount(Decimal("10.00"), 3)
    assert sum(result) == Decimal("10.00")
    assert len(result) == 3

