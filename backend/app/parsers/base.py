from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(slots=True)
class RawTransaction:
    posted_date: date
    amount: Decimal
    merchant_raw: str
    source_txn_id: str | None
    confidence: float
    category: str | None = None


@dataclass(slots=True)
class ParseResult:
    provider: str
    source_type: str
    transactions: list[RawTransaction]
    warnings: list[str]
