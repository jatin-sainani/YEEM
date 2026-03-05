from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import encrypt_text
from app.db.base import Base
from app.db.models import ImportBatch, Transaction
from app.services.import_service import import_service
from app.utils.fingerprint import build_fingerprint, normalize_merchant


def _create_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return session_factory()


def test_import_batch_preview_includes_split_fields_defaults() -> None:
    db = _create_session()
    key = b"k" * 32
    batch = ImportBatch(
        source_type="csv",
        provider="discover",
        file_hash="hash-1",
        file_name="sample.csv",
        parsed_count=1,
        deduped_count=0,
        flagged_count=0,
        parser_warnings_json="[]",
        status="staged",
    )
    db.add(batch)
    db.flush()

    merchant = "Trader Joe's"
    merchant_norm = normalize_merchant(merchant)
    amount = Decimal("-14.25")
    db.add(
        Transaction(
            import_batch_id=batch.id,
            source="discover",
            source_txn_id="preview-1",
            posted_date=date(2026, 2, 1),
            amount=amount,
            currency="USD",
            merchant_raw_enc=encrypt_text(merchant, key),
            merchant_norm=merchant_norm,
            category="groceries",
            payment_origin="direct",
            needs_review=False,
            is_committed=False,
            is_deleted=False,
            is_split=False,
            my_split_amount=None,
            fingerprint=build_fingerprint(
                posted_date=date(2026, 2, 1),
                amount=amount,
                merchant_norm=merchant_norm,
                source_txn_id="preview-1",
            ),
            extra_json=None,
        )
    )
    db.commit()

    payload = import_service.get_import_batch(db=db, import_id=batch.id, data_key=key)

    assert len(payload.transactions) == 1
    assert payload.transactions[0].is_split is False
    assert payload.transactions[0].my_split_amount is None
