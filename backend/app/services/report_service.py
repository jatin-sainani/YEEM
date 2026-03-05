from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Transaction
from app.schemas.report import CategorySpend, MonthlyReportResponse


def _month_bounds(month: str) -> tuple[date, date]:
    year, month_index = [int(part) for part in month.split("-")]
    start = date(year, month_index, 1)
    if month_index == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month_index + 1, 1)
    return start, end


class ReportService:
    @staticmethod
    def monthly_report(db: Session, month: str) -> MonthlyReportResponse:
        start, end = _month_bounds(month)
        txns = db.scalars(
            select(Transaction).where(
                Transaction.is_committed.is_(True),
                Transaction.is_deleted.is_(False),
                Transaction.posted_date >= start,
                Transaction.posted_date < end,
            )
        ).all()

        total_direct = Decimal("0.00")
        total_others = Decimal("0.00")
        by_category: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

        for txn in txns:
            amount = Decimal(str(txn.amount))
            effective_amount = amount
            if amount < Decimal("0.00") and txn.is_split and txn.my_split_amount is not None:
                split_amount = Decimal(str(txn.my_split_amount))
                if split_amount > Decimal("0.00"):
                    effective_amount = -split_amount
            category = txn.category or "uncategorized"
            by_category[category] += effective_amount
            if txn.payment_origin == "others":
                total_others += effective_amount
            else:
                total_direct += effective_amount

        total_consumption = total_direct + total_others
        sorted_categories = sorted(by_category.items(), key=lambda item: item[1], reverse=True)
        return MonthlyReportResponse(
            month=month,
            total_direct=float(total_direct),
            total_others=float(total_others),
            total_consumption=float(total_consumption),
            by_category=[CategorySpend(category=name, amount=float(value)) for name, value in sorted_categories],
        )


report_service = ReportService()
