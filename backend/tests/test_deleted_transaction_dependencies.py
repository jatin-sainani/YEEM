from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import encrypt_text
from app.db.base import Base
from app.db.models import Transaction
from app.schemas.split import ParticipantInput, SplitDraftGenerateRequest
from app.services.report_service import report_service
from app.services.split_service import split_service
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
    category: str | None,
    payment_origin: str,
    is_committed: bool,
    is_deleted: bool,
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
        payment_origin=payment_origin,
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


def test_generate_drafts_ignores_deleted_transactions() -> None:
    db = _create_session()
    key = b"k" * 32
    kept = _create_transaction(
        db=db,
        key=key,
        source_txn_id="split-keep",
        posted_date=date(2026, 2, 10),
        amount=Decimal("-30.00"),
        merchant="Grocery Store",
        category="groceries",
        payment_origin="direct",
        is_committed=True,
        is_deleted=False,
    )
    deleted = _create_transaction(
        db=db,
        key=key,
        source_txn_id="split-delete",
        posted_date=date(2026, 2, 11),
        amount=Decimal("-40.00"),
        merchant="Restaurant",
        category="dining",
        payment_origin="direct",
        is_committed=True,
        is_deleted=True,
    )

    drafts = split_service.generate_drafts(
        db=db,
        payload=SplitDraftGenerateRequest(
            transaction_ids=[kept.id, deleted.id],
            group_id="default",
            participants=[
                ParticipantInput(name="Me", is_self=True),
                ParticipantInput(name="Roommate"),
            ],
        ),
    )

    assert len(drafts) == 1
    assert drafts[0].transaction_id == kept.id


def test_monthly_report_ignores_deleted_transactions() -> None:
    db = _create_session()
    key = b"k" * 32
    _create_transaction(
        db=db,
        key=key,
        source_txn_id="report-keep",
        posted_date=date(2026, 2, 15),
        amount=Decimal("-12.50"),
        merchant="Cafe",
        category="food",
        payment_origin="direct",
        is_committed=True,
        is_deleted=False,
    )
    _create_transaction(
        db=db,
        key=key,
        source_txn_id="report-delete",
        posted_date=date(2026, 2, 16),
        amount=Decimal("-25.00"),
        merchant="Shared Dinner",
        category="shared",
        payment_origin="others",
        is_committed=True,
        is_deleted=True,
    )

    report = report_service.monthly_report(db=db, month="2026-02")

    assert abs(report.total_direct - (-12.5)) < 0.0001
    assert abs(report.total_others - 0.0) < 0.0001
    assert abs(report.total_consumption - (-12.5)) < 0.0001
    assert len(report.by_category) == 1
    assert report.by_category[0].category == "food"
    assert abs(report.by_category[0].amount - (-12.5)) < 0.0001


def test_monthly_report_uses_split_adjusted_amount_for_totals_and_category() -> None:
    db = _create_session()
    key = b"k" * 32
    _create_transaction(
        db=db,
        key=key,
        source_txn_id="split-adjusted-direct",
        posted_date=date(2026, 2, 20),
        amount=Decimal("-100.00"),
        merchant="Shared Dinner",
        category="food",
        payment_origin="direct",
        is_committed=True,
        is_deleted=False,
        is_split=True,
        my_split_amount=Decimal("40.00"),
    )
    _create_transaction(
        db=db,
        key=key,
        source_txn_id="split-adjusted-direct-2",
        posted_date=date(2026, 2, 21),
        amount=Decimal("-10.00"),
        merchant="Coffee",
        category="food",
        payment_origin="direct",
        is_committed=True,
        is_deleted=False,
    )
    _create_transaction(
        db=db,
        key=key,
        source_txn_id="split-adjusted-others",
        posted_date=date(2026, 2, 22),
        amount=Decimal("-30.00"),
        merchant="Team Lunch",
        category="shared",
        payment_origin="others",
        is_committed=True,
        is_deleted=False,
    )

    report = report_service.monthly_report(db=db, month="2026-02")

    assert abs(report.total_direct - (-50.0)) < 0.0001
    assert abs(report.total_others - (-30.0)) < 0.0001
    assert abs(report.total_consumption - (-80.0)) < 0.0001
    by_category = {item.category: item.amount for item in report.by_category}
    assert abs(by_category["food"] - (-50.0)) < 0.0001
    assert abs(by_category["shared"] - (-30.0)) < 0.0001
