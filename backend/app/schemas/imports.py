from datetime import date, datetime

from pydantic import BaseModel


class ImportBatchResponse(BaseModel):
    id: int
    source_type: str
    provider: str
    file_name: str
    parsed_count: int
    deduped_count: int
    flagged_count: int
    status: str
    created_at: datetime


class StagedTransactionPreview(BaseModel):
    id: int
    posted_date: date
    amount: float
    merchant_raw: str
    category: str | None
    needs_review: bool
    is_split: bool
    my_split_amount: float | None
    fingerprint: str


class ImportBatchDetailResponse(ImportBatchResponse):
    warnings: list[str]
    transactions: list[StagedTransactionPreview]


class ImportCommitResponse(BaseModel):
    import_batch_id: int
    committed_count: int
    skipped_count: int
    status: str
