from datetime import date

from pydantic import BaseModel, Field


class TransactionResponse(BaseModel):
    id: int
    source: str
    source_txn_id: str | None
    posted_date: date
    amount: float
    currency: str
    merchant_raw: str
    merchant_norm: str
    category: str | None
    payment_origin: str
    needs_review: bool
    is_committed: bool
    fingerprint: str


class TransactionPatchRequest(BaseModel):
    category: str | None = Field(default=None, max_length=64)
    payment_origin: str | None = Field(default=None, pattern="^(direct|others)$")
    needs_review: bool | None = None
    merchant_raw: str | None = None
    amount: float | None = None
    posted_date: date | None = None
    save_category_rule: bool = False
