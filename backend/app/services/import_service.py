from __future__ import annotations

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import decrypt_text, encrypt_text
from app.db.models import ImportBatch, Transaction
from app.schemas.imports import ImportBatchDetailResponse, ImportBatchResponse, StagedTransactionPreview
from app.services.category_service import apply_category_rules
from app.services.parser_service import parse_upload
from app.utils.fingerprint import build_fingerprint, normalize_merchant


class ImportService:
    @staticmethod
    def _decode_warnings(raw_json: str | None) -> list[str]:
        if not raw_json:
            return []
        try:
            loaded = json.loads(raw_json)
            if isinstance(loaded, list):
                return [str(item) for item in loaded]
        except Exception:
            return []
        return []

    @staticmethod
    def import_file(
        db: Session,
        *,
        file_name: str,
        file_bytes: bytes,
        source_hint: str | None,
        data_key: bytes,
    ) -> ImportBatchDetailResponse:
        file_hash = hashlib.sha256(file_bytes).hexdigest()
        existing = db.scalar(select(ImportBatch).where(ImportBatch.file_hash == file_hash))
        if existing:
            return ImportService.get_import_batch(db=db, import_id=existing.id, data_key=data_key)

        parse_result = parse_upload(file_name=file_name, file_bytes=file_bytes, source_hint=source_hint)
        batch = ImportBatch(
            source_type=parse_result.source_type,
            provider=parse_result.provider,
            file_hash=file_hash,
            file_name=file_name,
            parser_warnings_json=json.dumps(parse_result.warnings),
            status="staged",
        )
        db.add(batch)
        db.flush()

        parsed_count = 0
        deduped_count = 0
        flagged_count = 0
        batch_fingerprints: set[str] = set()

        for parsed in parse_result.transactions:
            parsed_count += 1
            merchant_norm = normalize_merchant(parsed.merchant_raw)
            fingerprint = build_fingerprint(
                posted_date=parsed.posted_date,
                amount=parsed.amount,
                merchant_norm=merchant_norm,
                source_txn_id=parsed.source_txn_id,
            )

            if fingerprint in batch_fingerprints:
                deduped_count += 1
                continue

            existing_txn = db.scalar(select(Transaction.id).where(Transaction.fingerprint == fingerprint))
            if existing_txn:
                deduped_count += 1
                continue

            batch_fingerprints.add(fingerprint)

            needs_review = parsed.confidence < 0.90 or parsed.merchant_raw.strip() == ""
            if needs_review:
                flagged_count += 1

            category = parsed.category or apply_category_rules(db=db, merchant_norm=merchant_norm)

            txn = Transaction(
                import_batch_id=batch.id,
                source=parse_result.provider,
                source_txn_id=parsed.source_txn_id,
                posted_date=parsed.posted_date,
                amount=parsed.amount,
                currency="USD",
                merchant_raw_enc=encrypt_text(parsed.merchant_raw, data_key),
                merchant_norm=merchant_norm,
                category=category,
                payment_origin="direct",
                needs_review=needs_review,
                is_committed=False,
                is_split=False,
                my_split_amount=None,
                fingerprint=fingerprint,
                extra_json=json.dumps({"warnings": parse_result.warnings}),
            )
            db.add(txn)

        batch.parsed_count = parsed_count
        batch.deduped_count = deduped_count
        batch.flagged_count = flagged_count
        if parsed_count == 0:
            batch.status = "needs_attention"
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise ValueError(
                "Duplicate transactions detected during import. "
                "This file may contain repeated entries already staged in the same batch."
            ) from exc
        db.refresh(batch)
        return ImportService.get_import_batch(db=db, import_id=batch.id, data_key=data_key)

    @staticmethod
    def get_import_batch(db: Session, *, import_id: int, data_key: bytes) -> ImportBatchDetailResponse:
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == import_id))
        if not batch:
            raise ValueError("Import batch not found.")
        staged = db.scalars(select(Transaction).where(Transaction.import_batch_id == import_id)).all()
        warnings = ImportService._decode_warnings(batch.parser_warnings_json)
        if not warnings and batch.parsed_count == 0:
            warnings = [
                "No transactions extracted from this file.",
                "If this is a scanned receipt PDF, add OCR support or import a CSV statement.",
            ]
        transaction_previews = [
            StagedTransactionPreview(
                id=tx.id,
                posted_date=tx.posted_date,
                amount=float(tx.amount),
                merchant_raw=decrypt_text(tx.merchant_raw_enc, data_key),
                category=tx.category,
                needs_review=tx.needs_review,
                is_split=tx.is_split,
                my_split_amount=float(tx.my_split_amount) if tx.my_split_amount is not None else None,
                fingerprint=tx.fingerprint,
            )
            for tx in staged
        ]
        return ImportBatchDetailResponse(
            id=batch.id,
            source_type=batch.source_type,
            provider=batch.provider,
            file_name=batch.file_name,
            parsed_count=batch.parsed_count,
            deduped_count=batch.deduped_count,
            flagged_count=batch.flagged_count,
            status=batch.status,
            created_at=batch.created_at,
            warnings=warnings,
            transactions=transaction_previews,
        )

    @staticmethod
    def commit_import_batch(db: Session, *, import_id: int) -> tuple[int, int, str]:
        batch = db.scalar(select(ImportBatch).where(ImportBatch.id == import_id))
        if not batch:
            raise ValueError("Import batch not found.")

        transactions = db.scalars(select(Transaction).where(Transaction.import_batch_id == import_id)).all()
        committed = 0
        skipped = 0
        for txn in transactions:
            if txn.needs_review:
                skipped += 1
                continue
            if txn.is_committed:
                continue
            txn.is_committed = True
            committed += 1

        batch.status = "committed" if skipped == 0 else "partial_committed"
        db.commit()
        return committed, skipped, batch.status

    @staticmethod
    def serialize_batch(batch: ImportBatch) -> ImportBatchResponse:
        return ImportBatchResponse(
            id=batch.id,
            source_type=batch.source_type,
            provider=batch.provider,
            file_name=batch.file_name,
            parsed_count=batch.parsed_count,
            deduped_count=batch.deduped_count,
            flagged_count=batch.flagged_count,
            status=batch.status,
            created_at=batch.created_at,
        )


import_service = ImportService()
