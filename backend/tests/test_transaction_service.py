from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import decrypt_text, encrypt_text
from app.db.base import Base
from app.db.models import Transaction
from app.schemas.transaction import TransactionPatchRequest
from app.services.transaction_service import transaction_service
from app.utils.fingerprint import build_fingerprint, normalize_merchant


def _create_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return session_factory()


def test_patch_transaction_updates_amount_merchant_and_category() -> None:
    db = _create_session()
    key = b"k" * 32
    merchant = "Whole Foods"
    merchant_norm = normalize_merchant(merchant)
    tx = Transaction(
        import_batch_id=None,
        source="discover",
        source_txn_id="tx-1",
        posted_date=date(2026, 2, 1),
        amount=Decimal("-10.00"),
        currency="USD",
        merchant_raw_enc=encrypt_text(merchant, key),
        merchant_norm=merchant_norm,
        category=None,
        payment_origin="direct",
        needs_review=False,
        is_committed=False,
        fingerprint=build_fingerprint(
            posted_date=date(2026, 2, 1),
            amount=Decimal("-10.00"),
            merchant_norm=merchant_norm,
            source_txn_id="tx-1",
        ),
        extra_json=None,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)

    updated = transaction_service.patch_transaction(
        db=db,
        data_key=key,
        transaction_id=tx.id,
        patch=TransactionPatchRequest(
            amount=-12.34,
            merchant_raw="Whole Foods Market",
            category="groceries",
        ),
    )

    assert updated.category == "groceries"
    assert abs(updated.amount - (-12.34)) < 0.0001
    assert updated.merchant_raw == "Whole Foods Market"
    refreshed = db.get(Transaction, tx.id)
    assert refreshed is not None
    assert decrypt_text(refreshed.merchant_raw_enc, key) == "Whole Foods Market"

