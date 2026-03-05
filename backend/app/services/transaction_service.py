from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decrypt_text, encrypt_text
from app.db.models import Transaction
from app.schemas.transaction import TransactionPatchRequest, TransactionResponse
from app.services.category_service import save_category_rule
from app.utils.fingerprint import build_fingerprint
from app.utils.fingerprint import normalize_merchant


class TransactionService:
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
        statement = select(Transaction).where(Transaction.is_committed.is_(True))
        if from_date:
            statement = statement.where(Transaction.posted_date >= from_date)
        if to_date:
            statement = statement.where(Transaction.posted_date <= to_date)
        if category:
            statement = statement.where(Transaction.category == category)
        if unreconciled:
            statement = statement.where(Transaction.needs_review.is_(True))

        transactions = db.scalars(statement.order_by(Transaction.posted_date.desc(), Transaction.id.desc())).all()
        return [
            TransactionResponse(
                id=tx.id,
                source=tx.source,
                source_txn_id=tx.source_txn_id,
                posted_date=tx.posted_date,
                amount=float(tx.amount),
                currency=tx.currency,
                merchant_raw=decrypt_text(tx.merchant_raw_enc, data_key),
                merchant_norm=tx.merchant_norm,
                category=tx.category,
                payment_origin=tx.payment_origin,
                needs_review=tx.needs_review,
                is_committed=tx.is_committed,
                fingerprint=tx.fingerprint,
            )
            for tx in transactions
        ]

    @staticmethod
    def patch_transaction(
        db: Session,
        data_key: bytes,
        *,
        transaction_id: int,
        patch: TransactionPatchRequest,
    ) -> TransactionResponse:
        transaction = db.scalar(select(Transaction).where(Transaction.id == transaction_id))
        if not transaction:
            raise ValueError("Transaction not found.")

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
            fingerprint=transaction.fingerprint,
        )


transaction_service = TransactionService()
