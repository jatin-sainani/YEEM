from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Allocation, Participant, SplitDraft, SplitItem, Transaction
from app.schemas.split import (
    AllocationResponse,
    DraftItemInput,
    ParticipantInput,
    SplitDraftGenerateRequest,
    SplitDraftResponse,
    SplitItemResponse,
)


def _split_amount(total: Decimal, participants: int) -> list[Decimal]:
    if participants <= 0:
        return []
    base = (total / Decimal(participants)).quantize(Decimal("0.01"))
    amounts = [base for _ in range(participants)]
    remainder = (total - sum(amounts)).quantize(Decimal("0.01"))
    if remainder != Decimal("0.00"):
        amounts[0] = (amounts[0] + remainder).quantize(Decimal("0.01"))
    return amounts


class SplitService:
    @staticmethod
    def _upsert_participants(db: Session, participants: list[ParticipantInput]) -> dict[str, Participant]:
        by_name: dict[str, Participant] = {}
        for participant in participants:
            existing = db.scalar(select(Participant).where(Participant.name == participant.name))
            if existing:
                existing.splitwise_user_id = participant.splitwise_user_id
                existing.is_self = participant.is_self
                existing.active = True
                by_name[participant.name] = existing
                continue
            created = Participant(
                name=participant.name,
                splitwise_user_id=participant.splitwise_user_id,
                is_self=participant.is_self,
                active=True,
            )
            db.add(created)
            db.flush()
            by_name[participant.name] = created
        return by_name

    @staticmethod
    def _serialize_draft(draft: SplitDraft) -> SplitDraftResponse:
        return SplitDraftResponse(
            id=draft.id,
            transaction_id=draft.transaction_id,
            mode=draft.mode,
            group_id=draft.group_id,
            status=draft.status,
            total_amount=float(draft.total_amount),
            created_at=draft.created_at,
            items=[
                SplitItemResponse(
                    id=item.id,
                    name=item.name,
                    qty=float(item.qty),
                    unit_price=float(item.unit_price),
                    total_price=float(item.total_price),
                )
                for item in draft.items
            ],
            allocations=[
                AllocationResponse(
                    participant_name=allocation.participant_name,
                    participant_splitwise_user_id=allocation.participant_splitwise_user_id,
                    share_amount=float(allocation.share_amount),
                    split_item_id=allocation.split_item_id,
                )
                for allocation in draft.allocations
            ],
        )

    @staticmethod
    def generate_drafts(db: Session, payload: SplitDraftGenerateRequest) -> list[SplitDraftResponse]:
        if not payload.participants:
            raise ValueError("At least one participant is required.")

        participant_map = SplitService._upsert_participants(db, payload.participants)
        participant_names = [participant.name for participant in payload.participants]
        item_map: dict[int, list[DraftItemInput]] = defaultdict(list)
        for item in payload.items:
            item_map[item.transaction_id].append(item)

        statement = select(Transaction).where(
            Transaction.is_committed.is_(True),
            Transaction.is_deleted.is_(False),
        )
        if payload.transaction_ids:
            statement = statement.where(Transaction.id.in_(payload.transaction_ids))
        transactions = db.scalars(statement).all()

        created_drafts: list[SplitDraft] = []
        for transaction in transactions:
            existing = db.scalar(
                select(SplitDraft).where(
                    SplitDraft.transaction_id == transaction.id,
                    SplitDraft.status.in_(["draft", "approved", "pushed"]),
                )
            )
            if existing:
                continue

            mode = "item" if item_map.get(transaction.id) else "transaction"
            draft = SplitDraft(
                transaction_id=transaction.id,
                mode=mode,
                group_id=payload.group_id,
                status="draft",
                total_amount=transaction.amount,
            )
            db.add(draft)
            db.flush()

            if mode == "item":
                for item in item_map[transaction.id]:
                    qty = Decimal(str(item.qty)).quantize(Decimal("0.01"))
                    unit_price = Decimal(str(item.unit_price)).quantize(Decimal("0.01"))
                    total_price = (qty * unit_price).quantize(Decimal("0.01"))
                    split_item = SplitItem(
                        split_draft_id=draft.id,
                        name=item.name,
                        qty=qty,
                        unit_price=unit_price,
                        total_price=total_price,
                    )
                    db.add(split_item)
                    db.flush()

                    target_participants = item.participant_names or participant_names
                    split_values = _split_amount(total_price, len(target_participants))
                    for idx, participant_name in enumerate(target_participants):
                        participant_record = participant_map.get(participant_name)
                        if not participant_record:
                            continue
                        allocation = Allocation(
                            split_draft_id=draft.id,
                            split_item_id=split_item.id,
                            participant_name=participant_name,
                            participant_splitwise_user_id=participant_record.splitwise_user_id,
                            share_amount=split_values[idx],
                        )
                        db.add(allocation)
            else:
                total_amount = Decimal(str(transaction.amount)).quantize(Decimal("0.01"))
                split_values = _split_amount(total_amount, len(participant_names))
                for idx, participant_name in enumerate(participant_names):
                    participant_record = participant_map.get(participant_name)
                    if not participant_record:
                        continue
                    allocation = Allocation(
                        split_draft_id=draft.id,
                        split_item_id=None,
                        participant_name=participant_name,
                        participant_splitwise_user_id=participant_record.splitwise_user_id,
                        share_amount=split_values[idx],
                    )
                    db.add(allocation)

            created_drafts.append(draft)

        db.commit()
        for draft in created_drafts:
            db.refresh(draft)
        return [SplitService._serialize_draft(draft) for draft in created_drafts]

    @staticmethod
    def list_drafts(db: Session) -> list[SplitDraftResponse]:
        drafts = db.scalars(select(SplitDraft).order_by(SplitDraft.created_at.desc())).all()
        return [SplitService._serialize_draft(draft) for draft in drafts]


split_service = SplitService()
