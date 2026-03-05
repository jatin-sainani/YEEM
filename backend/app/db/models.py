from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def now_utc() -> datetime:
    return datetime.now(UTC)


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_type: Mapped[str] = mapped_column(String(10))
    provider: Mapped[str] = mapped_column(String(64))
    file_hash: Mapped[str] = mapped_column(String(64), index=True)
    file_name: Mapped[str] = mapped_column(String(256))
    parsed_count: Mapped[int] = mapped_column(default=0)
    deduped_count: Mapped[int] = mapped_column(default=0)
    flagged_count: Mapped[int] = mapped_column(default=0)
    parser_warnings_json: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="uploaded")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=now_utc,
        onupdate=now_utc,
    )

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="import_batch")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    import_batch_id: Mapped[int | None] = mapped_column(ForeignKey("import_batches.id"))
    source: Mapped[str] = mapped_column(String(64))
    source_txn_id: Mapped[str | None] = mapped_column(String(128))
    posted_date: Mapped[date] = mapped_column(Date, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    merchant_raw_enc: Mapped[str] = mapped_column(Text)
    merchant_norm: Mapped[str] = mapped_column(String(256), index=True)
    category: Mapped[str | None] = mapped_column(String(64))
    payment_origin: Mapped[str] = mapped_column(String(10), default="direct")
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    is_committed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_split: Mapped[bool] = mapped_column(Boolean, default=False)
    my_split_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    extra_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=now_utc,
        onupdate=now_utc,
    )

    import_batch: Mapped[ImportBatch | None] = relationship(back_populates="transactions")
    split_drafts: Mapped[list["SplitDraft"]] = relationship(back_populates="transaction")


class CategoryRule(Base):
    __tablename__ = "category_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pattern: Mapped[str] = mapped_column(String(255), index=True)
    category: Mapped[str] = mapped_column(String(64), index=True)
    priority: Mapped[int] = mapped_column(default=100)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Participant(Base):
    __tablename__ = "participants"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    splitwise_user_id: Mapped[str | None] = mapped_column(String(64))
    is_self: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class SplitDraft(Base):
    __tablename__ = "split_drafts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    transaction_id: Mapped[int] = mapped_column(ForeignKey("transactions.id"), index=True)
    mode: Mapped[str] = mapped_column(String(20))
    group_id: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=now_utc,
        onupdate=now_utc,
    )

    transaction: Mapped[Transaction] = relationship(back_populates="split_drafts")
    items: Mapped[list["SplitItem"]] = relationship(back_populates="split_draft")
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="split_draft")
    splitwise_link: Mapped["SplitwiseLink | None"] = relationship(back_populates="split_draft")


class SplitItem(Base):
    __tablename__ = "split_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    split_draft_id: Mapped[int] = mapped_column(ForeignKey("split_drafts.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    qty: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("1"))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    split_draft: Mapped[SplitDraft] = relationship(back_populates="items")
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="split_item")


class Allocation(Base):
    __tablename__ = "allocations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    split_draft_id: Mapped[int] = mapped_column(ForeignKey("split_drafts.id"), index=True)
    split_item_id: Mapped[int | None] = mapped_column(ForeignKey("split_items.id"))
    participant_name: Mapped[str] = mapped_column(String(120), index=True)
    participant_splitwise_user_id: Mapped[str | None] = mapped_column(String(64))
    share_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    split_draft: Mapped[SplitDraft] = relationship(back_populates="allocations")
    split_item: Mapped[SplitItem | None] = relationship(back_populates="allocations")


class SplitwiseLink(Base):
    __tablename__ = "splitwise_links"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    split_draft_id: Mapped[int] = mapped_column(ForeignKey("split_drafts.id"), unique=True)
    splitwise_expense_id: Mapped[str] = mapped_column(String(64), index=True)
    pushed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    split_draft: Mapped[SplitDraft] = relationship(back_populates="splitwise_link")
