from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decrypt_text, encrypt_text
from app.db.models import SplitDraft, Transaction
from app.schemas.transaction import (
    TransactionDeleteResponse,
    TransactionPatchRequest,
    TransactionResponse,
)
from app.services.category_service import save_category_rule
from app.utils.fingerprint import build_fingerprint
from app.utils.fingerprint import normalize_merchant


class TransactionNotFoundError(ValueError):
    pass


class TransactionDeleteConflictError(ValueError):
    pass


class TransactionService:
    @staticmethod
    def _serialize_transaction(transaction: Transaction, data_key: bytes) -> TransactionResponse:
        return TransactionResponse(
            id=transaction.id,
            source=transaction.source,
            source_txn_id=transaction.source_txn_id,
            posted_date=transaction.posted_date,
            amount=float(transaction.amount),
            currency=transaction.currency,
            merchant_raw=decrypt_text(transaction.merchant_raw_enc, data_key),
            merchant_norm=transaction.merchant_norm,
            category=transaction.category,
            payment_origin=transaction.payment_origin,
            needs_review=transaction.needs_review,
            is_committed=transaction.is_committed,
            is_split=transaction.is_split,
            my_split_amount=float(transaction.my_split_amount) if transaction.my_split_amount is not None else None,
            fingerprint=transaction.fingerprint,
        )

    @staticmethod
    def _validate_split_fields(transaction: Transaction) -> None:
        amount = Decimal(str(transaction.amount)).quantize(Decimal("0.01"))
        if not transaction.is_split:
            transaction.my_split_amount = None
            return
        if amount >= Decimal("0.00"):
            raise ValueError("Split can only be enabled for expense transactions.")
        if transaction.my_split_amount is None:
            raise ValueError("My split amount is required when split is enabled.")
        my_split_amount = Decimal(str(transaction.my_split_amount)).quantize(Decimal("0.01"))
        if my_split_amount <= Decimal("0.00"):
            raise ValueError("My split amount must be greater than 0.")
        if my_split_amount > abs(amount):
            raise ValueError("My split amount cannot exceed the transaction expense amount.")
        transaction.my_split_amount = my_split_amount

    @staticmethod
    def list_transactions(
        db: Session,
        data_key: bytes,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        category: str | None = None,
        unreconciled: bool = False,
    ) -> list[TransactionResponse]:
        statement = select(Transaction).where(
            Transaction.is_committed.is_(True),
            Transaction.is_deleted.is_(False),
        )
        if from_date:
            statement = statement.where(Transaction.posted_date >= from_date)
        if to_date:
            statement = statement.where(Transaction.posted_date <= to_date)
        if category:
            statement = statement.where(Transaction.category == category)
        if unreconciled:
            statement = statement.where(Transaction.needs_review.is_(True))

        transactions = db.scalars(statement.order_by(Transaction.posted_date.desc(), Transaction.id.desc())).all()
        return [TransactionService._serialize_transaction(tx, data_key) for tx in transactions]

    @staticmethod
    def patch_transaction(
        db: Session,
        data_key: bytes,
        *,
        transaction_id: int,
        patch: TransactionPatchRequest,
    ) -> TransactionResponse:
        transaction = db.scalar(
            select(Transaction).where(
                Transaction.id == transaction_id,
                Transaction.is_deleted.is_(False),
            )
        )
        if not transaction:
            raise TransactionNotFoundError("Transaction not found.")

        fingerprint_changed = False

        if patch.category is not None:
            transaction.category = patch.category
        if patch.payment_origin is not None:
            transaction.payment_origin = patch.payment_origin
        if patch.needs_review is not None:
            transaction.needs_review = patch.needs_review
        if patch.amount is not None:
            transaction.amount = Decimal(str(patch.amount)).quantize(Decimal("0.01"))
            fingerprint_changed = True
        if patch.posted_date is not None:
            transaction.posted_date = patch.posted_date
            fingerprint_changed = True
        if patch.merchant_raw is not None:
            transaction.merchant_raw_enc = encrypt_text(patch.merchant_raw, data_key)
            transaction.merchant_norm = normalize_merchant(patch.merchant_raw)
            fingerprint_changed = True

        if patch.is_split is not None:
            transaction.is_split = patch.is_split
        if "my_split_amount" in patch.model_fields_set:
            if patch.my_split_amount is None:
                transaction.my_split_amount = None
            else:
                transaction.my_split_amount = Decimal(str(patch.my_split_amount)).quantize(
                    Decimal("0.01")
                )

        TransactionService._validate_split_fields(transaction)

        if fingerprint_changed:
            new_fingerprint = build_fingerprint(
                posted_date=transaction.posted_date,
                amount=Decimal(str(transaction.amount)),
                merchant_norm=transaction.merchant_norm,
                source_txn_id=transaction.source_txn_id,
            )
            existing_id = db.scalar(
                select(Transaction.id).where(
                    Transaction.fingerprint == new_fingerprint,
                    Transaction.id != transaction.id,
                )
            )
            if existing_id:
                raise ValueError("Edited transaction duplicates an existing transaction.")
            transaction.fingerprint = new_fingerprint
        if patch.save_category_rule and transaction.category:
            save_category_rule(db=db, merchant_norm=transaction.merchant_norm, category=transaction.category)

        db.commit()
        db.refresh(transaction)
        return TransactionService._serialize_transaction(transaction, data_key)

    @staticmethod
    def soft_delete_transaction(
        db: Session,
        *,
        transaction_id: int,
    ) -> TransactionDeleteResponse:
        transaction = db.scalar(
            select(Transaction).where(
                Transaction.id == transaction_id,
                Transaction.is_deleted.is_(False),
            )
        )
        if not transaction:
            raise TransactionNotFoundError("Transaction not found.")
        if not transaction.is_committed:
            raise ValueError("Only committed transactions can be deleted.")

        linked_draft_id = db.scalar(
            select(SplitDraft.id).where(SplitDraft.transaction_id == transaction.id).limit(1)
        )
        if linked_draft_id is not None:
            raise TransactionDeleteConflictError(
                "Cannot delete transaction with existing split drafts."
            )

        transaction.is_deleted = True
        db.commit()
        return TransactionDeleteResponse(id=transaction.id, deleted=True)


transaction_service = TransactionService()
