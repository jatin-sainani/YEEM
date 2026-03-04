from datetime import date
from decimal import Decimal

from app.utils.fingerprint import build_fingerprint, normalize_merchant


def test_normalize_merchant() -> None:
    assert normalize_merchant("  Whole Foods #123!  ") == "whole foods 123"


def test_fingerprint_is_stable() -> None:
    value_a = build_fingerprint(
        posted_date=date(2026, 3, 1),
        amount=Decimal("42.10"),
        merchant_norm="whole foods",
        source_txn_id="abc-123",
    )
    value_b = build_fingerprint(
        posted_date=date(2026, 3, 1),
        amount=Decimal("42.10"),
        merchant_norm="whole foods",
        source_txn_id="abc-123",
    )
    assert value_a == value_b

