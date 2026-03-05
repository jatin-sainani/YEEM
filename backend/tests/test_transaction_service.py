from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import decrypt_text, encrypt_text
from app.db.base import Base
from app.db.models import SplitDraft, Transaction
from app.schemas.transaction import TransactionPatchRequest
from app.services.transaction_service import (
    TransactionDeleteConflictError,
    TransactionNotFoundError,
    transaction_service,
)
from app.utils.fingerprint import build_fingerprint, normalize_merchant


def _create_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return session_factory()


def _create_transaction(
    *,
    db,
    key: bytes,
    source_txn_id: str,
    posted_date: date,
    amount: Decimal,
    merchant: str,
    category: str | None = None,
    is_committed: bool = True,
    is_deleted: bool = False,
    is_split: bool = False,
    my_split_amount: Decimal | None = None,
) -> Transaction:
    merchant_norm = normalize_merchant(merchant)
    tx = Transaction(
        import_batch_id=None,
        source="discover",
        source_txn_id=source_txn_id,
        posted_date=posted_date,
        amount=amount,
        currency="USD",
        merchant_raw_enc=encrypt_text(merchant, key),
        merchant_norm=merchant_norm,
        category=category,
        payment_origin="direct",
        needs_review=False,
        is_committed=is_committed,
        is_deleted=is_deleted,
        is_split=is_split,
        my_split_amount=my_split_amount,
        fingerprint=build_fingerprint(
            posted_date=posted_date,
            amount=amount,
            merchant_norm=merchant_norm,
            source_txn_id=source_txn_id,
        ),
        extra_json=None,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def test_patch_transaction_updates_amount_merchant_and_category() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-1",
        posted_date=date(2026, 2, 1),
        amount=Decimal("-10.00"),
        merchant="Whole Foods",
        is_committed=False,
    )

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


def test_soft_delete_transaction_sets_is_deleted() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-soft-delete",
        posted_date=date(2026, 2, 2),
        amount=Decimal("-8.00"),
        merchant="Trader Joes",
        is_committed=True,
    )

    deleted = transaction_service.soft_delete_transaction(db=db, transaction_id=tx.id)

    assert deleted.id == tx.id
    assert deleted.deleted is True
    refreshed = db.get(Transaction, tx.id)
    assert refreshed is not None
    assert refreshed.is_deleted is True


def test_soft_delete_transaction_rejects_non_committed() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-staged",
        posted_date=date(2026, 2, 3),
        amount=Decimal("-5.00"),
        merchant="Target",
        is_committed=False,
    )

    with pytest.raises(ValueError, match="Only committed transactions can be deleted."):
        transaction_service.soft_delete_transaction(db=db, transaction_id=tx.id)


def test_soft_delete_transaction_rejects_when_split_draft_exists() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-with-draft",
        posted_date=date(2026, 2, 4),
        amount=Decimal("-22.00"),
        merchant="Costco",
        is_committed=True,
    )
    db.add(
        SplitDraft(
            transaction_id=tx.id,
            mode="transaction",
            group_id="default",
            status="draft",
            total_amount=Decimal("-22.00"),
        )
    )
    db.commit()

    with pytest.raises(
        TransactionDeleteConflictError,
        match="Cannot delete transaction with existing split drafts.",
    ):
        transaction_service.soft_delete_transaction(db=db, transaction_id=tx.id)


def test_list_transactions_excludes_soft_deleted_rows() -> None:
    db = _create_session()
    key = b"k" * 32
    kept = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-keep",
        posted_date=date(2026, 2, 5),
        amount=Decimal("-11.00"),
        merchant="Walmart",
        is_committed=True,
        is_deleted=False,
    )
    _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-hidden",
        posted_date=date(2026, 2, 6),
        amount=Decimal("-12.00"),
        merchant="Best Buy",
        is_committed=True,
        is_deleted=True,
    )

    result = transaction_service.list_transactions(db=db, data_key=key)

    assert len(result) == 1
    assert result[0].id == kept.id


def test_patch_transaction_deleted_row_raises_not_found() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-deleted",
        posted_date=date(2026, 2, 7),
        amount=Decimal("-14.00"),
        merchant="Whole Foods",
        is_committed=True,
        is_deleted=True,
    )

    with pytest.raises(TransactionNotFoundError, match="Transaction not found."):
        transaction_service.patch_transaction(
            db=db,
            data_key=key,
            transaction_id=tx.id,
            patch=TransactionPatchRequest(category="groceries"),
        )


def test_patch_transaction_accepts_valid_split_expense() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-split-valid",
        posted_date=date(2026, 2, 8),
        amount=Decimal("-30.00"),
        merchant="Restaurant",
    )

    updated = transaction_service.patch_transaction(
        db=db,
        data_key=key,
        transaction_id=tx.id,
        patch=TransactionPatchRequest(is_split=True, my_split_amount=12.5),
    )

    assert updated.is_split is True
    assert updated.my_split_amount is not None
    assert abs(updated.my_split_amount - 12.5) < 0.0001


def test_patch_transaction_rejects_split_for_income() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-split-income",
        posted_date=date(2026, 2, 9),
        amount=Decimal("45.00"),
        merchant="Payroll",
    )

    with pytest.raises(ValueError, match="Split can only be enabled for expense transactions."):
        transaction_service.patch_transaction(
            db=db,
            data_key=key,
            transaction_id=tx.id,
            patch=TransactionPatchRequest(is_split=True, my_split_amount=10),
        )


@pytest.mark.parametrize(
    "patch",
    [
        TransactionPatchRequest(is_split=True),
        TransactionPatchRequest(is_split=True, my_split_amount=0),
    ],
)
def test_patch_transaction_rejects_missing_or_zero_my_split(
    patch: TransactionPatchRequest,
) -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-split-required",
        posted_date=date(2026, 2, 10),
        amount=Decimal("-25.00"),
        merchant="Groceries",
    )

    with pytest.raises(ValueError, match="My split amount"):
        transaction_service.patch_transaction(
            db=db,
            data_key=key,
            transaction_id=tx.id,
            patch=patch,
        )


def test_patch_transaction_rejects_my_split_above_abs_amount() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-split-too-high",
        posted_date=date(2026, 2, 11),
        amount=Decimal("-20.00"),
        merchant="Cafe",
    )

    with pytest.raises(
        ValueError, match="My split amount cannot exceed the transaction expense amount."
    ):
        transaction_service.patch_transaction(
            db=db,
            data_key=key,
            transaction_id=tx.id,
            patch=TransactionPatchRequest(is_split=True, my_split_amount=30),
        )


def test_patch_transaction_unchecking_split_clears_my_split() -> None:
    db = _create_session()
    key = b"k" * 32
    tx = _create_transaction(
        db=db,
        key=key,
        source_txn_id="tx-split-clear",
        posted_date=date(2026, 2, 12),
        amount=Decimal("-40.00"),
        merchant="Utilities",
        is_split=True,
        my_split_amount=Decimal("18.00"),
    )

    updated = transaction_service.patch_transaction(
        db=db,
        data_key=key,
        transaction_id=tx.id,
        patch=TransactionPatchRequest(is_split=False, my_split_amount=None),
    )

    assert updated.is_split is False
    assert updated.my_split_amount is None
