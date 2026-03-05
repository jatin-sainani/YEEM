from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import encrypt_text
from app.db.models import Allocation, Participant, SplitDraft, SplitwiseLink, Transaction
from app.services.auth_service import auth_service
from app.utils.fingerprint import build_fingerprint, normalize_merchant


class SplitwiseService:
    @staticmethod
    def set_token(token: str) -> None:
        auth_service.set_splitwise_token(token)

    @staticmethod
    def _get_token() -> str:
        token = auth_service.get_splitwise_token()
        if not token:
            raise ValueError("Splitwise API token is not configured.")
        return token

    @staticmethod
    def _build_payload(db: Session, draft: SplitDraft) -> dict[str, Any]:
        allocations = db.scalars(select(Allocation).where(Allocation.split_draft_id == draft.id)).all()
        if not allocations:
            raise ValueError("No allocations found for split draft.")

        owed_by_user: dict[str, Decimal] = {}
        user_ids: dict[str, str] = {}
        for allocation in allocations:
            if not allocation.participant_splitwise_user_id:
                raise ValueError(f"Missing Splitwise user id for participant '{allocation.participant_name}'.")
            owed_by_user.setdefault(allocation.participant_name, Decimal("0.00"))
            owed_by_user[allocation.participant_name] += Decimal(str(allocation.share_amount))
            user_ids[allocation.participant_name] = allocation.participant_splitwise_user_id

        participant_records = db.scalars(
            select(Participant).where(Participant.name.in_(list(user_ids.keys())))
        ).all()
        self_names = {participant.name for participant in participant_records if participant.is_self}
        payer_name = next(iter(self_names), allocations[0].participant_name)
        total_cost = Decimal(str(draft.total_amount)).quantize(Decimal("0.01"))
        users_payload = []
        for name, user_id in user_ids.items():
            owed = owed_by_user.get(name, Decimal("0.00")).quantize(Decimal("0.01"))
            paid = total_cost if name == payer_name else Decimal("0.00")
            users_payload.append(
                {
                    "user_id": user_id,
                    "paid_share": f"{paid:.2f}",
                    "owed_share": f"{owed:.2f}",
                }
            )

        description = f"YEEM split draft #{draft.id}"
        return {
            "group_id": draft.group_id,
            "description": description,
            "cost": f"{total_cost:.2f}",
            "users": users_payload,
        }

    @staticmethod
    def push_draft(db: Session, draft_id: int) -> str:
        draft = db.scalar(select(SplitDraft).where(SplitDraft.id == draft_id))
        if not draft:
            raise ValueError("Split draft not found.")
        payload = SplitwiseService._build_payload(db=db, draft=draft)

        if settings.dry_run_splitwise:
            splitwise_id = f"dryrun-{draft_id}-{int(datetime.now(UTC).timestamp())}"
        else:
            token = SplitwiseService._get_token()
            headers = {"Authorization": f"Bearer {token}"}
            with httpx.Client(timeout=30.0) as client:
                response = client.post(
                    f"{settings.splitwise_base_url}/create_expense",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                body = response.json()
                splitwise_id = str(
                    body.get("expense", {}).get("id")
                    or (body.get("expenses", [{}])[0].get("id") if body.get("expenses") else "")
                    or f"splitwise-{draft.id}"
                )

        existing_link = db.scalar(select(SplitwiseLink).where(SplitwiseLink.split_draft_id == draft.id))
        if not existing_link:
            db.add(SplitwiseLink(split_draft_id=draft.id, splitwise_expense_id=splitwise_id))
        draft.status = "pushed"
        db.commit()
        return splitwise_id

    @staticmethod
    def sync_group_expenses(db: Session, *, group_id: str, self_user_id: str | None, data_key: bytes) -> int:
        token = SplitwiseService._get_token()
        headers = {"Authorization": f"Bearer {token}"}
        with httpx.Client(timeout=30.0) as client:
            response = client.get(
                f"{settings.splitwise_base_url}/get_expenses",
                headers=headers,
                params={"group_id": group_id, "limit": 100},
            )
            response.raise_for_status()
            body = response.json()

        expenses = body.get("expenses", [])
        inserted = 0
        for expense in expenses:
            expense_id = str(expense.get("id"))
            amount = Decimal(str(expense.get("cost", "0"))).quantize(Decimal("0.01"))
            description = expense.get("description") or "Splitwise expense"
            raw_date = str(expense.get("date") or datetime.now(UTC).date())
            try:
                posted_date = datetime.fromisoformat(raw_date.replace("Z", "+00:00")).date()
            except ValueError:
                posted_date = datetime.now(UTC).date()
            created_by = str((expense.get("created_by") or {}).get("id") or "")
            payment_origin = "direct" if self_user_id and created_by == str(self_user_id) else "others"
            merchant_norm = normalize_merchant(description)
            fingerprint = build_fingerprint(
                posted_date=posted_date,
                amount=amount,
                merchant_norm=merchant_norm,
                source_txn_id=f"splitwise:{expense_id}",
            )

            existing = db.scalar(select(Transaction).where(Transaction.fingerprint == fingerprint))
            if existing:
                continue

            db.add(
                Transaction(
                    import_batch_id=None,
                    source="splitwise",
                    source_txn_id=f"splitwise:{expense_id}",
                    posted_date=posted_date,
                    amount=amount,
                    currency="USD",
                    merchant_raw_enc=encrypt_text(description, data_key),
                    merchant_norm=merchant_norm,
                    category="shared",
                    payment_origin=payment_origin,
                    needs_review=False,
                    is_committed=True,
                    is_split=False,
                    my_split_amount=None,
                    fingerprint=fingerprint,
                    extra_json=None,
                )
            )
            inserted += 1

        db.commit()
        return inserted


splitwise_service = SplitwiseService()
